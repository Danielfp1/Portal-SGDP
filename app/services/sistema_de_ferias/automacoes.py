# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import os
import re
import traceback
import unicodedata
from datetime import datetime

# Imports de terceiros
from markupsafe import Markup

# Imports locais
from app.services.sistema_de_ferias.sistema_de_ferias import (
    editar_ferias_service,
    excluir_ferias_service,
    listar_automacoes_service,
    salvar_automacao_service,
)
from app.utils.exceptions import ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.rhnet_utils import acessar_rhnet, lancar_gozo_ferias
from app.utils.sei_API_utils import (
    requisicao_cancelar_disponibilizacao_bloco,
    requisicao_cancelar_documento,
    requisicao_concluir_processo,
    requisicao_consultar_bloco,
    requisicao_consultar_documento,
    requisicao_consultar_processo,
    requisicao_disponibilizar_bloco,
    requisicao_enviar_processo,
    requisicao_excluir_documento,
    requisicao_incluir_despacho,
    requisicao_incluir_documento_bloco,
    requisicao_incluir_documento_generico_sei,
    requisicao_reabrir_processo,
    requisicao_retirar_documento_bloco,
)
from app.utils.selenium_utils import iniciar_chrome

# =================================================================================================================================================================
# Auxiliares gerais
# =================================================================================================================================================================

def _dados_do_sei(response, acao):
    """Valida a resposta da API do SEI e devolve o bloco `data`. Na falha, a mensagem traz o motivo do SEI."""

    try:
        resposta = response.json() if response.content else {}

    except ValueError as erro:
        # Página de erro em HTML (rota fora do ar, proxy) no lugar do JSON da API.
        raise RuntimeError(f"A API do SEI não respondeu à {acao} (erro {response.status_code}).") from erro

    if str(resposta.get("status", "")).lower() not in ("success", "sucesso"):
        mensagem = resposta.get("message") or f"A API do SEI não concluiu a {acao}."

        # A API devolve em `message` só um texto genérico ("Erro ao retirar documento do bloco.") e o motivo do SEI no
        # fim do `traceback`, na linha da falha do zeep, que pode ocupar mais de uma linha. Sem a falha do zeep, o motivo
        # é a última linha, a da exceção que a API pegou.
        linhas = [linha.strip() for linha in str(resposta.get("traceback") or "").splitlines() if linha.strip()]
        falha = next((indice for indice in range(len(linhas) - 1, -1, -1) if "Fault:" in linhas[indice]), None)

        if falha is not None:
            motivo = " ".join(linhas[falha:]).split("Fault:", 1)[1].strip()
        else:
            motivo = linhas[-1] if linhas else ""

        raise RuntimeError(f"{mensagem} {motivo}".strip())

    return resposta.get("data") or {}

def status_da_automacao(automacoes):
    """Status da esteira; quem ainda não tem o campo entra no primeiro passo."""

    return (automacoes or {}).get("status") or "aguardando_concessao"

def rotulo_da_etapa(status):
    """Texto do status da esteira como a tela mostra, no badge de cada linha."""

    if status == "aguardando_concessao":
        return "aguardando concessão"

    elif status == "aguardando_assinatura_concessao":
        return "aguardando assinatura concessão"

    elif status == "aguardando_despacho":
        return "aguardando despacho"

    elif status == "aguardando_assinatura_despacho":
        return "aguardando assinatura despacho"

    elif status == "aguardando_encaminhamento":
        return "aguardando encaminhamento"

    elif status == "aguardando_rhnet":
        return "aguardando RHNet"

    elif status == "concluido":
        return "concluído"

    return status

def _documento_da_etapa(campo):
    """
    Nome, artigo e anotação do documento que a esteira gera e põe no bloco de assinatura. O artigo
    concorda as mensagens ("gerada a concessão", "gerado o despacho") e a anotação identifica o
    documento dentro do bloco.
    """

    if campo == "concessao":
        return "concessão", "a", "Concessão de férias"

    return "despacho", "o", "Despacho de férias"

def _assinaturas_minimas(campo):
    """Assinaturas que o documento precisa ter para a esteira seguir: a concessão passa pelas unidades
    superiores, o despacho só pela Gerente de Folha."""

    return 2 if campo == "concessao" else 1

def blocos_de_assinatura():
    """Blocos do SEI que a tela oferece, gerados pela SUFOP. Só eles recebem documentos da esteira."""

    return [
        {"id": 1927078, "descricao": "Concessão de férias", "documento": "concessao"},
        {"id": 1544038, "descricao": "Tânia assinar SUFOP - FÉRIAS", "documento": "despacho"},
    ]

def buscar_bloco(id_bloco):
    """Bloco da lista da tela, ou None: só esses podem ser consultados e receber documentos."""

    try:
        id_bloco = int(id_bloco)
    except (TypeError, ValueError):
        return None

    return next((bloco for bloco in blocos_de_assinatura() if bloco["id"] == id_bloco), None)

def _minimo_do_bloco(id_bloco):
    """Assinaturas mínimas dos documentos do bloco, pelo documento que ele recebe na tela; fora da lista, conta como o da concessão."""

    return _assinaturas_minimas((buscar_bloco(id_bloco) or {}).get("documento", "concessao"))

def _retirar_do_bloco(id_bloco, documentos):
    """
    Retira os documentos do bloco de assinatura. O SEI não deixa a unidade retirar documento de bloco
    disponibilizado: nesse caso a disponibilização é cancelada antes e, terminada a retirada, o bloco volta a ser
    disponibilizado se ainda tiver documento esperando assinatura, para as unidades superiores seguirem assinando.

    Devolve {documento: motivo} das retiradas que falharam e o aviso de quando o bloco não pôde ser disponibilizado de
    novo. Levanta erro quando nada chegou a ser retirado (bloco ou cancelamento que falham).
    """

    disponibilizado = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco), "consulta do bloco").get("Estado") == "D"

    if disponibilizado:
        _dados_do_sei(requisicao_cancelar_disponibilizacao_bloco("06630", id_bloco), "operação de cancelar a disponibilização")

    falhas = {}

    for documento in documentos:
        try:
            _dados_do_sei(requisicao_retirar_documento_bloco("06630", id_bloco, documento), "retirada do bloco")

        except Exception as e:
            logging.warning(f"Documento {documento} não saiu do bloco {id_bloco}: {e}")
            falhas[documento] = str(e)

    if not disponibilizado:
        return falhas, None

    # Bloco aberto que devia estar disponibilizado deixa as unidades superiores sem os documentos: o aviso diz isso.
    try:
        restantes = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco").get("Protocolos") or []
        minimo = _minimo_do_bloco(id_bloco)

        if any(len(protocolo.get("Assinaturas") or []) < minimo for protocolo in restantes):
            _dados_do_sei(requisicao_disponibilizar_bloco("06630", id_bloco), "disponibilização do bloco")

    except Exception as e:
        logging.error(f"O bloco {id_bloco} não foi disponibilizado de novo depois da retirada: {e}\n{traceback.format_exc()}")
        return falhas, f"O bloco {id_bloco} ficou aberto: disponibilize de novo pelo \"Ver bloco\". {e}"

    return falhas, None

def _tirar_dos_blocos_da_esteira(documento, blocos_do_documento, bloco_gravado=None):
    """
    Retira o documento dos blocos da esteira em que ele está (`blocos_do_documento` é o "Blocos" da consulta do documento
    no SEI): os da tela e o `bloco_gravado` pela esteira ao gerá-lo. Só sai dos que ainda o têm, então documento já
    retirado à mão não gera aviso. Nenhuma falha levanta erro: devolve um aviso por retirada que falhou, com o motivo do SEI.
    """

    # O SEI devolve o IdBloco como texto, por isso a comparação é por texto.
    da_esteira = {str(bloco["id"]) for bloco in blocos_de_assinatura()} | ({str(bloco_gravado)} if bloco_gravado else set())
    blocos = sorted({str(bloco.get("IdBloco")) for bloco in blocos_do_documento or []} & da_esteira)

    avisos = []

    for id_bloco in blocos:
        try:
            falhas, aviso = _retirar_do_bloco(id_bloco, [documento])
            avisos += [f"Não saiu do bloco {id_bloco}: {motivo}" for motivo in falhas.values()]
            avisos += [aviso] if aviso else []

        except Exception as e:
            logging.warning(f"Documento {documento} não saiu do bloco {id_bloco}: {e}")
            avisos.append(f"Não saiu do bloco {id_bloco}: {e}")

    return avisos

def _garantir_aberto_na_sufop(processo):
    """
    Deixa o processo aberto na SUFOP antes de a esteira incluir, apagar ou enviar documento: o envio da última parcela
    o fecha lá, e ele pode estar só na unidade do servidor quando uma parcela muda ou volta para a esteira. Devolve as
    unidades (número do SEI) em que o processo está aberto, já com a SUFOP.
    """

    dados = _dados_do_sei(
        requisicao_consultar_processo("06630", processo, SinRetornarUnidadesProcedimentoAberto="S"), "consulta do processo"
    )

    # O SEI devolve o IdUnidade como texto e sem o 0 inicial: a comparação é por número, e a SUFOP é 6630.
    abertas = {
        int(item["Unidade"]["IdUnidade"])
        for item in dados.get("UnidadesProcedimentoAberto") or []
        if str((item.get("Unidade") or {}).get("IdUnidade") or "").isdigit()
    }

    if 6630 not in abertas:
        _dados_do_sei(requisicao_reabrir_processo("6630", processo), "reabertura do processo na SUFOP")
        abertas.add(6630)

    return abertas

# =================================================================================================================================================================
# Documentos do SEI (concessão e despacho)
# =================================================================================================================================================================

def preencher_modelo(arquivo, nome, valores):
    """
    Lê o `arquivo` da pasta de modelos em Z: e troca cada @placeholder@ pelo valor da chave sem as arrobas, escapado para
    não quebrar o HTML. O valor que já é HTML pronto, como o link para outro documento do SEI, vem como Markup e entra sem
    escapar. `nome` é o documento já com a contração, para as mensagens ("da concessão", "do despacho").
    """

    # Lê o modelo em Z:, com erro acionável quando a rede não responde. Os modelos oficiais ficam em Z:
    # para a equipe ajustar o texto sem passar por deploy, como os demais documentos gerados pelo Portal.
    try:
        with open(rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\{arquivo}", encoding="utf-8") as modelo:
            documento = modelo.read()

    except FileNotFoundError as erro:
        raise RuntimeError(
            f"Modelo {nome} não encontrado em Z:. Verifique o arquivo templates-sei\\{arquivo}."
        ) from erro

    except OSError as erro:
        raise RuntimeError(
            f"Não foi possível ler o modelo {nome} em Z:: {erro}"
        ) from erro

    for chave, valor in valores.items():
        # Markup é subclasse de str, então é testado antes. quote=False porque o texto entra no corpo do
        # documento, nunca dentro de atributo; o href do link já sai escapado pelo Markup.
        texto = valor if isinstance(valor, Markup) else html.escape(str(valor), quote=False)
        documento = documento.replace(f"@{chave}@", texto)

    # Se o modelo oficial em Z: tiver algum @placeholder@ que o Portal não preenche, a esteira não gera o documento.
    # O \w aceita letra acentuada: um @lotação@ escrito no modelo não passa batido para o SEI.
    restantes = sorted(set(re.findall(r"@\w+@", documento)))

    if restantes:
        raise RuntimeError(
            f"O modelo {nome} tem campos que o Portal não preenche: {', '.join(restantes)}."
        )

    return documento

def _exigir_dados(solicitacao, campos, nome):
    """
    Barra o documento quando falta algum dado da parcela, em vez de gravar "None" ou um campo vazio no SEI. `campos` são
    pares (campo da linha, rótulo da mensagem), e `nome` é o documento já com o artigo ("a concessão", "o despacho").
    """

    faltando = [
        rotulo
        for campo, rotulo in campos
        if solicitacao.get(campo) is None or not str(solicitacao.get(campo)).strip()
    ]

    if faltando:
        raise RuntimeError(
            f"Dados faltando para montar {nome}: {', '.join(faltando)}."
        )

# =================================================================================================================================================================
# Esteira
# =================================================================================================================================================================

# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Auxiliares
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------

class AssinaturaPendente(Exception):
    """O documento (concessão ou despacho) ainda não tem as assinaturas mínimas. Não é falha: nada é gravado."""

class FalhaParcial(RuntimeError):
    """
    Falha de uma etapa que já produziu dados a guardar, como a concessão que entrou no processo mas
    não no bloco. `extras` vai para o registro de erro, e a nova tentativa parte deles.
    """

    def __init__(self, mensagem, extras):
        super().__init__(mensagem)
        self.extras = extras

def _registro_da_etapa(campo, mesclar, automacoes, situacao, mensagem, usuario_id, extras=None):
    """
    Monta o valor do campo da etapa. Sempre um dicionário novo: o SQLAlchemy não
    detecta alteração feita dentro do JSON já carregado. `mesclar` é a etapa que complementa o
    registro de outra, como a verificação da assinatura, que entra dentro da concessão.
    """

    if mesclar:
        anterior = automacoes.get(campo) or {}
        return {**anterior, "erro": mensagem} if situacao == "erro" else {**anterior, **(extras or {}), "erro": None}

    return {
        "situacao": situacao,
        "mensagem": mensagem,
        "executado_em": datetime.now().isoformat(timespec="seconds"),
        "usuario_id": usuario_id,
        **(extras or {}),
    }

def _gerar_no_bloco(campo, solicitacao, automacoes, opcoes, incluir, extras=None):
    """
    Passo comum da concessão e do despacho: inclui o documento no processo, pela API do SEI, e o põe
    no bloco de assinatura escolhido na tela. `incluir` monta o documento, deixa o processo aberto na SUFOP e chama a
    API, devolvendo a resposta; só roda quando o documento ainda não existe, porque a nova tentativa de quem já o tem no
    processo mas não entrou no bloco reaproveita o documento em vez de gerar um segundo. `extras` vai para o
    registro do documento junto com o número, também quando a entrada no bloco falha.
    """

    nome, artigo, anotacao = _documento_da_etapa(campo)

    bloco = opcoes.get("bloco")
    if not bloco:
        raise RuntimeError(f"Selecione o bloco de assinatura antes de gerar {artigo} {nome}.")

    anterior = automacoes.get(campo) or {}
    documento, link = anterior.get("documento"), anterior.get("link")

    if not documento:
        dados = _dados_do_sei(incluir(), f"inclusão d{artigo} {nome}")
        documento, link = dados.get("DocumentoFormatado"), dados.get("LinkAcesso")

    gerado = {"documento": documento, "link": link, **(extras or {})}

    try:
        # 06630 é o código da SUFOP na API do SEI, e a unidade que gerou os blocos de assinatura.
        _dados_do_sei(
            requisicao_incluir_documento_bloco(
                "06630", bloco["id"], documento, f"{anotacao}: {solicitacao.get('nome') or ''}"
            ),
            "inclusão no bloco",
        )

    except Exception as e:
        raise FalhaParcial(
            f"{nome.capitalize()} {documento} gerad{artigo}, mas não entrou no bloco {bloco['id']}: {e}", gerado
        ) from e

    return f"Gerad{artigo} e incluíd{artigo} no bloco {bloco['id']}", {
        **gerado,
        "bloco": bloco["id"],
        "incluida_no_bloco_em": datetime.now().isoformat(timespec="seconds"),
    }

def _verificar_assinaturas(campo, automacoes, usuario_id):
    """
    As duas verificações, a da concessão e a do despacho: confere no SEI se o documento já tem as assinaturas mínimas,
    colhidas no bloco. Assinado, ele sai dos blocos da esteira em que estiver, para que o bloco permanente
    não acumule documentos antigos.
    """

    nome, artigo, _ = _documento_da_etapa(campo)
    minimo = _assinaturas_minimas(campo)

    registro = automacoes.get(campo) or {}
    documento = registro.get("documento")

    if not documento:
        raise RuntimeError(f"{nome.capitalize()} sem o número do documento: confira o processo no SEI.")

    # Os blocos em que o documento está vêm na mesma consulta das assinaturas, como na verificação da SUPONTO.
    dados = _dados_do_sei(
        requisicao_consultar_documento("06630", documento, sinRetornarAssinaturas="S", sinRetornarBlocos="S"),
        f"consulta d{artigo} {nome}",
    )
    assinaturas = dados.get("Assinaturas") or []

    if len(assinaturas) < minimo:
        raise AssinaturaPendente(f"{len(assinaturas)} de {minimo} assinatura{'s' if minimo > 1 else ''}")

    extras = {
        "assinada_em": datetime.now().isoformat(timespec="seconds"),
        "assinaturas": [assinatura.get("Nome") for assinatura in assinaturas],
        "verificada_por": usuario_id,
    }

    # A assinatura é o que importa: se a retirada falhar, a esteira segue e a célula mostra o aviso com o motivo do SEI.
    avisos = _tirar_dos_blocos_da_esteira(documento, dados.get("Blocos"), registro.get("bloco"))

    if avisos:
        extras["aviso"] = " ".join(avisos)

    return f"Assinad{artigo}", extras

def _tipo_do_servidor(solicitacao):
    """
    Tipo do grupo de cargo do servidor, em minúsculas e sem acento, para comparar por trecho com o texto livre que vem do
    RHNet ("cargo efetivo", "cargo em comissao", "contrato temporario"). Ele decide a lei citada na concessão e se o
    despacho e o envio passam pela SUCA.
    """

    decomposto = unicodedata.normalize("NFD", str(solicitacao.get("tipo_grupo_cargo") or "").strip())
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()

def _executar_concessao(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo a concessão das férias, pelo modelo oficial em Z:, e a põe no bloco de assinatura, onde as unidades
    superiores colhem as assinaturas. Dado inconsistente vira erro, que a esteira registra na tela sem avançar o status:
    nenhum documento incompleto entra no processo.
    """

    def incluir():
        # Campos que o documento exige, com o nome usado na mensagem de erro.
        _exigir_dados(solicitacao, (
            ("nome", "nome do servidor"),
            ("cpf", "CPF"),
            ("cargo", "cargo"),
            ("vinculo", "vínculo"),
            ("lotacao", "lotação"),
            ("dias", "quantidade de dias"),
            ("parcela", "parcela"),
            ("inicio_aquisitivo", "início do período aquisitivo"),
            ("fim_aquisitivo", "fim do período aquisitivo"),
            ("inicio_gozo", "início do usufruto"),
            ("fim_gozo", "fim do usufruto"),
        ), "a concessão")

        # A lei citada sai do tipo do grupo de cargo do servidor.
        tipo = _tipo_do_servidor(solicitacao)

        if "contrato temporario" in tipo:
            lei = 'art. 10, IV, alínea "c", da Lei n.º 20.918, de 21 de dezembro de 2020'

        elif "comiss" in tipo:
            lei = "art. 128, da Lei n.º 20.756, de 28 de janeiro de 2020"

        elif "efetivo" in tipo:
            lei = "art. 118, da Lei n.º 13.909, de 25 de setembro de 2001"

        # Sem saber o tipo não dá para citar a lei, e citar a errada invalida a concessão.
        else:
            raise RuntimeError(
                f"Não foi possível identificar a lei aplicável: o grupo de cargo do servidor está como "
                f"\"{solicitacao.get('tipo_grupo_cargo') or '—'}\". Corrija o cargo no RHNet e gere a concessão novamente."
            )

        # A linha "Parcela" do documento: 1 vira "1ª parcela".
        parcela = str(solicitacao.get("parcela") or "").strip()

        if not parcela.isdigit():
            raise RuntimeError(
                f"Parcela inválida no cadastro das férias: \"{solicitacao.get('parcela')}\". Esperado o número da parcela."
            )

        # As datas já chegam da API em dd/mm/aaaa e o CPF já vem mascarado.
        corpo = preencher_modelo("corpoTexto_Concessao-Ferias.html", "da concessão", {
            "cpf": solicitacao.get("cpf"),
            "nome_completo": solicitacao.get("nome"),
            "cargo": solicitacao.get("cargo"),
            "vinculo": solicitacao.get("vinculo"),
            "lotacao": solicitacao.get("lotacao"),
            "lei": lei,
            "quantia_dias": solicitacao.get("dias"),
            "inicio_aquisitivo": solicitacao.get("inicio_aquisitivo"),
            "fim_aquisitivo": solicitacao.get("fim_aquisitivo"),
            "status_parcela": f"{int(parcela)}ª parcela",
            "inicio_usufruto": solicitacao.get("inicio_gozo"),
            "fim_usufruto": solicitacao.get("fim_gozo"),
        })

        # Só com o documento montado o processo é reaberto na SUFOP, se for preciso: ele pode ter saído de lá com o
        # envio de outra parcela, ou estar só na unidade do servidor.
        _garantir_aberto_na_sufop(solicitacao.get("processo"))

        return requisicao_incluir_documento_generico_sei(
            "06630",
            solicitacao.get("processo"),
            14174,  # Tipo "Concessão de Férias" no SEI.
            ConteudoSecoes=[
                {"Nome": "Corpo do Texto", "Conteudo": corpo},
                {"Nome": "Data do documento", "Conteudo": ""},
                {"Nome": "Rodapé", "Conteudo": ""},
            ],
        )

    return _gerar_no_bloco("concessao", solicitacao, automacoes, opcoes, incluir)

def _executar_despacho(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o despacho conclusivo, pelo modelo oficial em Z:, e o põe no bloco de assinatura para a Gerente de
    Folha assinar. O despacho identifica o servidor, cita a folha em que a parcela vai ser lançada e a concessão assinada
    e encaminha à SUCA, que anexa a concessão no GED, e à unidade dele; o de contrato temporário encaminha só à unidade.
    A unidade fica gravada com o despacho: o envio, depois da assinatura, vai para a mesma que o texto cita.
    """

    # O despacho já gerado, que só não entrou no bloco, cita a unidade gravada com ele.
    anterior = automacoes.get("despacho") or {}
    unidade = anterior.get("unidade_envio") if anterior.get("documento") else solicitacao.get("unidade_envio")

    def incluir():
        if not unidade:
            raise RuntimeError(
                "A unidade do servidor não tem número no SEI: confira a modulação e a lotação do vínculo antes de gerar o despacho."
            )

        concessao = automacoes.get("concessao") or {}
        documento_concessao = concessao.get("documento")

        if not str(documento_concessao or "").strip():
            raise RuntimeError("Concessão sem o número do documento: confira o processo no SEI.")

        # A unidade citada é a do envio, que pode ser outra que a lotação do vínculo citada na concessão. O nome e o
        # cargo de quem assina já estão fixos no modelo.
        _exigir_dados({**solicitacao, "lotacao": unidade.get("nome")}, (
            ("nome", "nome do servidor"),
            ("cpf", "CPF"),
            ("cargo", "cargo"),
            ("lotacao", "unidade do servidor"),
            ("referencia", "referência da folha"),
        ), "o despacho")

        # O link da concessão foi gravado quando ela foi gerada. A concessão de antes disso o busca no SEI, já com o
        # processo aberto na SUFOP; nos demais casos o processo só é reaberto com o documento montado, logo abaixo.
        link_concessao = concessao.get("link")

        if not link_concessao:
            _garantir_aberto_na_sufop(solicitacao.get("processo"))
            link_concessao = _dados_do_sei(
                requisicao_consultar_documento("06630", documento_concessao), "consulta da concessão"
            ).get("LinkAcesso")

        if not link_concessao:
            raise RuntimeError(f"O SEI não devolveu o link da concessão {documento_concessao}: confira o documento no processo.")

        # Contrato temporário não passa pela SUCA: o modelo dele não tem o parágrafo que encaminha a concessão para o GED.
        if "contrato temporario" in _tipo_do_servidor(solicitacao):
            modelo = "corpoTexto_Despacho_Conclusivo-Ferias-TEMPORARIO.html"
        else:
            modelo = "corpoTexto_Despacho_Conclusivo-Ferias.html"

        # Mesmos nomes de placeholder do modelo da concessão; o CPF já vem mascarado da API. A referência é a folha da
        # parcela ("10/2026"), decidida no cadastro. O número da concessão entra como link para ela, como na Gratificação
        # de Formação Avançada, dentro do <b> que o modelo põe em volta. O format do Markup escapa o link e o número.
        corpo = preencher_modelo(modelo, "do despacho", {
            "nome_completo": solicitacao.get("nome"),
            "cpf": solicitacao.get("cpf"),
            "cargo": solicitacao.get("cargo"),
            "lotacao": unidade.get("nome"),
            "referencia": solicitacao.get("referencia"),
            "documento_concessao": Markup('<a target="_blank" rel="noopener noreferrer" href="{}">{}</a>').format(
                link_concessao, documento_concessao
            ),
        })

        # Só com o documento montado o processo é reaberto na SUFOP, se for preciso: ele pode ter saído de lá com o
        # envio de outra parcela, ou estar só na unidade do servidor.
        _garantir_aberto_na_sufop(solicitacao.get("processo"))

        # O 4º argumento é a seção "Endereçamento-assunto" do despacho.
        return requisicao_incluir_despacho(
            "06630",
            solicitacao.get("processo"),
            solicitacao.get("nome"),
            '<p class="Texto_Alinhado_Esquerda"><b>Assunto: Requerimento de férias.</b></p>',
            corpo,
            "",
        )

    return _gerar_no_bloco("despacho", solicitacao, automacoes, opcoes, incluir, {"unidade_envio": unidade})

def _executar_encaminhamento(solicitacao, automacoes, usuario_id, opcoes):
    """
    Envia o processo à SUCA, que anexa a concessão no assentamento funcional, e à unidade do servidor, a
    mesma que o despacho cita; o de contrato temporário vai só à unidade, como o despacho dele cita. O
    processo continua aberto na SUFOP enquanto outra parcela dele ainda não chegou ao envio, e o envio da
    última o fecha lá. A unidade em que o processo já está aberto fica de fora do envio.
    """

    processo = solicitacao.get("processo")

    # O despacho gerado antes de a esteira gravar a unidade com ele usa a calculada agora.
    unidade = (automacoes.get("despacho") or {}).get("unidade_envio") or solicitacao.get("unidade_envio")

    if not unidade or not str(unidade.get("mdl") or "").strip():
        raise RuntimeError("A unidade do servidor não tem número no SEI: confira a modulação e a lotação do vínculo.")

    # 6627 é a SUCA, que anexa a concessão no assentamento funcional (GED); contrato temporário não passa por ela. No
    # envio, no concluir e no reabrir, a API do SEI não aceita o 0 inicial na unidade, nem na SUFOP nem nas de destino.
    suca = "contrato temporario" not in _tipo_do_servidor(solicitacao)
    destinos = list(dict.fromkeys((["6627"] if suca else []) + [str(int(unidade["mdl"]))]))
    manter_aberto = (solicitacao.get("outras_antes_do_envio") or 0) > 0

    abertas = _garantir_aberto_na_sufop(processo)
    pendentes = [destino for destino in destinos if int(destino) not in abertas]

    if pendentes:
        _dados_do_sei(
            requisicao_enviar_processo(
                "6630",
                processo,
                pendentes,
                SinManterAbertoUnidade="S" if manter_aberto else "N",
                SinEnviarEmailNotificacao="N",
            ),
            "operação de enviar o processo",
        )

    # Já aberto em todos os destinos, não há para onde enviar: a última parcela só fecha o processo na SUFOP.
    elif not manter_aberto:
        _dados_do_sei(requisicao_concluir_processo("6630", processo), "operação de concluir o processo na SUFOP")

    nome = unidade.get("nome") or unidade["mdl"]

    if suca:
        mensagem = f"Enviado à SUCA e à unidade {nome}" if pendentes else f"Já estava na SUCA e na unidade {nome}"
    else:
        mensagem = f"Enviado à unidade {nome}" if pendentes else f"Já estava na unidade {nome}"

    if manter_aberto:
        mensagem += " (segue aberto na SUFOP)"

    return mensagem, {"unidade": unidade, "destinos": destinos, "manteve_aberto_na_sufop": manter_aberto}

def _executar_rhnet(solicitacao, automacoes, usuario_id, opcoes):
    """
    Lança a parcela de gozo na programação de férias do RHNet, pelo Chrome que o lote abriu.

    A folha bloqueada não é falha da parcela: o bot levanta ErroFolhaBloqueada e a esteira registra
    a etapa como pendente, para ser repetida quando a folha abrir. O mesmo vale para o período
    aquisitivo que o RHNet ainda não abriu (ErroPeriodoAquisitivoNaoAberto), porque o anterior não
    completou os 30 dias.
    """

    mensagem = lancar_gozo_ferias(
        opcoes["driver"],
        solicitacao.get("cpf"),
        solicitacao.get("vinculo"),
        solicitacao.get("inicio_aquisitivo"),
        solicitacao.get("fim_aquisitivo"),
        solicitacao.get("inicio_gozo"),
        solicitacao.get("dias"),
    )

    return mensagem, {"inicio_gozo": solicitacao.get("inicio_gozo"), "dias": solicitacao.get("dias")}

def etapas_da_tela():
    """
    Um item por botão da tela, com o que o template e o JavaScript usam: os status em que o botão
    age, o texto do próprio botão, se ele pede um bloco de assinatura e se as solicitações vão numa
    requisição só. `lote` é do RHNet, que abre um Chrome para todas as parcelas de uma vez.
    """

    return {
        "concessao": {
            "exige": ["aguardando_concessao"],
            "rotulo": "Gerar concessão",
            "verbo": "Gerar a concessão",
            "exige_bloco": True,
            "lote": False,
        },
        "verificar": {
            # O mesmo botão confere a assinatura da concessão e a do despacho, e repete o envio do processo que
            # falhou depois da assinatura do despacho: o status da linha decide o que roda.
            "exige": ["aguardando_assinatura_concessao", "aguardando_assinatura_despacho", "aguardando_encaminhamento"],
            "rotulo": "Verificar assinatura",
            "verbo": "Verificar a assinatura",
            "exige_bloco": False,
            "lote": False,
        },
        "rhnet": {
            "exige": ["aguardando_rhnet"],
            "rotulo": "Incluir no RHNet",
            "verbo": "Incluir no RHNet",
            "exige_bloco": False,
            "lote": True,
        },
        "despacho": {
            "exige": ["aguardando_despacho"],
            "rotulo": "Gerar despacho",
            "verbo": "Gerar o despacho",
            "exige_bloco": True,
            "lote": False,
        },
    }

# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Services
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def listar_esteira_service(referencia=""):
    """
    Parcelas da esteira para a página de automações, na referência (folha) escolhida, com o status e o rótulo da etapa de
    cada uma. Sem escolha, ou com uma referência que já saiu da esteira, a página abre na da folha aberta; se ela não tem
    parcelas na esteira, na mais próxima, e no empate na posterior.
    """

    try:
        # A esteira inteira: as opções do filtro e a referência padrão saem dela, e o filtro é aplicado aqui.
        data = listar_automacoes_service()

        if data["status"] != "success":
            return data

        # O status da esteira e o rótulo dele vão prontos para o template, que usa o status no data-status da linha e o
        # rótulo no badge.
        solicitacoes = [
            {
                **item,
                "automacao_status": status_da_automacao(item.get("automacoes")),
                "automacao_rotulo": rotulo_da_etapa(status_da_automacao(item.get("automacoes"))),
            }
            for item in data.get("solicitacoes") or []
        ]

        # As opções do filtro são as referências da esteira, sem "todas as referências". A última pode ser
        # "sem-referencia", a das parcelas cadastradas antes de a referência existir.
        referencias = data.get("referencias") or []
        valores = [item["referencia"] for item in referencias]

        if referencia not in valores:
            # "10/2026" vira um número só (ano * 12 + mês - 1), a mesma conta da API.
            def mes_de(valor):
                mes, ano = valor.split("/")
                return int(ano) * 12 + int(mes) - 1

            # Sem a folha aberta (API que ainda não manda o campo), conta a partir do mês atual.
            hoje = datetime.now()
            alvo = mes_de(data["folha_aberta"]) if data.get("folha_aberta") else hoje.year * 12 + hoje.month - 1

            # Menor distância até a folha aberta; no empate, False (posterior) vem antes de True (anterior). Só a
            # esteira que tem apenas parcelas sem referência abre nelas.
            com_data = [valor for valor in valores if valor != "sem-referencia"]
            referencia = min(com_data, key=lambda valor: (abs(mes_de(valor) - alvo), mes_de(valor) < alvo), default="") or (
                valores[0] if valores else ""
            )

        return {
            "status": "success",
            "solicitacoes": [item for item in solicitacoes if (item.get("referencia") or "sem-referencia") == referencia],
            "referencias": referencias,
            "referencia": referencia,
        }

    except Exception as e:
        logging.error(f"Erro ao buscar as automações de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as automações de férias."}

def executar_etapas_service(acao, ids, bloco, usuario_id):
    """
    Botões da página de automações: executa a etapa em cada solicitação do lote e devolve um resultado por solicitação.
    `bloco` é o bloco de assinatura escolhido na tela, exigido pelas etapas que põem a concessão ou o despacho num bloco.

    A etapa do RHNet abre um Chrome só para o lote inteiro, porque o login no Expresso é o que mais demora, e passa o
    driver adiante em `opcoes`. As demais falam com a API do SEI, uma a uma. O lote roda na ordem da esteira, que a API
    devolve, e não na da tela, que o usuário ordena pela coluna que quiser: em cada vínculo, o período aquisitivo mais
    antigo vem antes, porque o RHNet só abre o período seguinte quando o anterior completa os 30 dias.
    """

    try:
        ids = [int(item) for item in ids]
        opcoes = {}
        etapa = etapas_da_tela().get(acao)

        # Só blocos da lista da tela recebem documentos, qualquer que seja o número enviado. Sem o bloco, nenhuma
        # solicitação é tocada, em vez de todas registrarem o mesmo erro.
        if etapa and etapa["exige_bloco"]:
            opcoes["bloco"] = buscar_bloco(bloco)

            if not opcoes["bloco"]:
                return {"status": "error", "message": "Selecione um bloco de assinatura válido."}

            # Cada bloco recebe o documento de uma etapa só: concessão e despacho não se misturam.
            if opcoes["bloco"]["documento"] != acao:
                return {"status": "error", "message": f"O bloco {opcoes['bloco']['id']} não recebe o documento desta etapa."}

        if not (etapa or {}).get("lote"):
            return {
                "status": "success",
                "resultados": [executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes) for solicitacao_id in ids],
            }

        # Sem a releitura, o lote fica na ordem recebida; quem saiu da esteira vai para o fim e é ignorado adiante.
        dados = listar_automacoes_service(ids=ids)

        if dados.get("status") == "success":
            posicao = {item["id"]: indice for indice, item in enumerate(dados.get("solicitacoes") or [])}
            ids = sorted(ids, key=lambda solicitacao_id: posicao.get(solicitacao_id, len(posicao)))

        try:

            # A credencial do Expresso é a que o usuário cadastrou na tela de login do Portal.
            with iniciar_chrome() as driver:
                realizar_login_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))
                acessar_rhnet(driver)

                return {
                    "status": "success",
                    "resultados": [
                        executar_etapa_service(acao, solicitacao_id, usuario_id, {**opcoes, "driver": driver}) for solicitacao_id in ids
                    ],
                }

        except Exception as e:

            # O Chrome que não abre e o login que falha derrubam o lote inteiro, não uma parcela: todas
            # recebem o mesmo motivo, em vez de a tela mostrar só um erro genérico de servidor.
            logging.error(f"Erro ao abrir o RHNet para a esteira de férias: {e}\n{traceback.format_exc()}")

            return {
                "status": "success",
                "resultados": [
                    {"id": solicitacao_id, "resultado": "erro", "mensagem": str(e), "automacoes": None, "status": None, "rotulo": ""}
                    for solicitacao_id in ids
                ],
            }

    except Exception as e:
        logging.error(f"Erro ao executar a automação de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao executar a automação."}

def executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes=None):
    """
    Executa uma etapa em uma solicitação e devolve o resultado para a tela: "sucesso", "erro", "pendente" (a etapa ainda
    depende de algo de fora, como as assinaturas) ou "ignorado" (o registro está em outra etapa). Relê o registro na API
    antes de agir e decide a etapa aqui, sem confiar no que o navegador enviou. `opcoes` leva o que a tela escolheu para
    a etapa, como o bloco de assinatura, já validado.
    """

    try:
        resposta = {"id": solicitacao_id, "resultado": "erro", "mensagem": "", "automacoes": None, "status": None, "rotulo": ""}

        dados = listar_automacoes_service(ids=[solicitacao_id])

        if dados["status"] != "success":
            resposta["mensagem"] = dados.get("message") or "Não foi possível reler o registro."
            return resposta

        solicitacao = next((item for item in dados.get("solicitacoes") or [] if item.get("id") == solicitacao_id), None)

        if not solicitacao:
            return {**resposta, "resultado": "ignorado", "mensagem": "registro não está mais na esteira"}

        # Parcela ainda pendente entra na esteira agora: nasce com o esqueleto, na etapa inicial. O que o cadastro já gravou
        # no JSON, como a marca de extemporânea, fica por cima do esqueleto.
        automacoes = {
            "status": "aguardando_concessao",
            "inicio": {"iniciada_em": datetime.now().isoformat(timespec="seconds"), "usuario_id": usuario_id},
            "concessao": None,
            "despacho": None,
            "encaminhamento": None,
            "rhnet": None,
            **(solicitacao.get("automacoes") or {}),
        }
        status_atual = status_da_automacao(automacoes)
        resposta.update({"automacoes": automacoes, "status": status_atual, "rotulo": rotulo_da_etapa(status_atual)})

        # Cada etapa tem o status que exige, o campo que grava no JSON e o status para onde leva. O botão "Verificar
        # assinatura" age em três delas (a assinatura da concessão, a do despacho e o envio do processo que falhou): o status
        # decide qual roda. As duas verificações não têm `executar`: rodam em _verificar_assinaturas, pelo campo.
        if acao == "concessao" and status_atual == "aguardando_concessao":
            campo, mesclar, proximo, executar = "concessao", False, "aguardando_assinatura_concessao", _executar_concessao

        elif acao == "verificar" and status_atual == "aguardando_assinatura_concessao":
            campo, mesclar, proximo, executar = "concessao", True, "aguardando_despacho", None

        elif acao == "despacho" and status_atual == "aguardando_despacho":
            campo, mesclar, proximo, executar = "despacho", False, "aguardando_assinatura_despacho", _executar_despacho

        elif acao == "verificar" and status_atual == "aguardando_assinatura_despacho":
            # Assinado o despacho, o envio do processo roda em seguida, no mesmo clique (ver o fim da função).
            campo, mesclar, proximo, executar = "despacho", True, "aguardando_encaminhamento", None

        elif acao == "verificar" and status_atual == "aguardando_encaminhamento":
            # A parcela que lançou no RHNet antes do despacho, na ordem antiga da esteira, conclui com o envio.
            lancada = (automacoes.get("rhnet") or {}).get("situacao") == "sucesso"
            proximo = "concluido" if lancada else "aguardando_rhnet"
            campo, mesclar, executar = "encaminhamento", False, _executar_encaminhamento

        elif acao == "rhnet" and status_atual == "aguardando_rhnet":
            campo, mesclar, proximo, executar = "rhnet", False, "concluido", _executar_rhnet

        else:
            return {**resposta, "resultado": "ignorado", "mensagem": f"está em \"{rotulo_da_etapa(status_atual)}\""}

        try:
            if executar:
                mensagem, extras = executar(solicitacao, automacoes, usuario_id, opcoes or {})
            else:
                mensagem, extras = _verificar_assinaturas(campo, automacoes, usuario_id)

        except (AssinaturaPendente, ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto) as e:
            # Ainda falta algo de fora, a assinatura, a folha do RHNet abrir ou o período anterior completar
            # os 30 dias: nada é gravado e a solicitação segue na mesma etapa, para ser repetida depois.
            return {**resposta, "resultado": "pendente", "mensagem": str(e)}

        except Exception as e:
            logging.error(f"Erro na automação {acao} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")

            # Uma FalhaParcial traz o que já foi feito (a concessão gerada), para a nova tentativa não refazer.
            novas = {
                **automacoes,
                "status": status_atual,
                campo: _registro_da_etapa(campo, mesclar, automacoes, "erro", str(e), usuario_id, getattr(e, "extras", None)),
            }
            salvo = salvar_automacao_service(solicitacao_id, status_atual, novas, usuario_id)

            return {**resposta, "mensagem": str(e), "automacoes": novas if salvo["status"] == "success" else automacoes}

        novas = {
            **automacoes,
            "status": proximo,
            campo: _registro_da_etapa(campo, mesclar, automacoes, "sucesso", mensagem, usuario_id, extras),
        }
        salvo = salvar_automacao_service(solicitacao_id, status_atual, novas, usuario_id)

        # A etapa rodou, mas o registro não pôde ser gravado: avisa em vez de dar sucesso. O log guarda o resultado inteiro e a
        # mensagem cita o documento gerado, para a nova tentativa não gerar outro sem ninguém saber do primeiro.
        if salvo["status"] != "success":
            logging.error(
                f"A etapa {acao} da solicitação {solicitacao_id} rodou, mas o resultado não foi salvo na API: "
                f"{salvo.get('message')}. Resultado: {novas}"
            )
            documento = (extras or {}).get("documento")
            citado = f" (documento {documento})" if documento else ""

            return {**resposta, "mensagem": f"{mensagem}{citado}, mas o resultado não foi salvo: {salvo.get('message') or ''}".strip()}

        # Despacho assinado: o processo vai para a SUCA (menos o de contrato temporário) e a unidade do servidor no mesmo
        # clique. A chamada relê o registro, já em "aguardando_encaminhamento", e o resultado dela (sucesso ou erro do
        # envio) é o da linha.
        if proximo == "aguardando_encaminhamento":
            envio = executar_etapa_service("verificar", solicitacao_id, usuario_id, opcoes)

            # Sem a releitura, a linha mostra o despacho assinado, ainda à espera do envio.
            if not envio.get("automacoes"):
                envio = {**envio, "automacoes": novas, "status": proximo, "rotulo": rotulo_da_etapa(proximo)}

            return {**envio, "mensagem": f"{mensagem} · {envio['mensagem']}"}

        return {
            **resposta,
            "resultado": "sucesso",
            "mensagem": mensagem,
            "automacoes": novas,
            "status": proximo,
            "rotulo": rotulo_da_etapa(proximo),
        }

    except Exception as e:
        # A falha vira o resultado da linha, como as da própria etapa, para o lote seguir com as outras solicitações.
        logging.error(f"Erro na automação {acao} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")
        return {
            "id": solicitacao_id,
            "resultado": "erro",
            "mensagem": "Erro no servidor ao executar a etapa.",
            "automacoes": None,
            "status": None,
            "rotulo": "",
        }

# =================================================================================================================================================================
# Blocos de assinatura
# =================================================================================================================================================================

def consultar_bloco_service(id_bloco):
    """Consulta o bloco de assinatura no SEI e devolve o resumo exibido no modal, com os códigos do SEI já traduzidos."""

    try:
        dados = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco")

        tipo = dados.get("Tipo") or ""
        estado = dados.get("Estado") or ""
        protocolos = dados.get("Protocolos") or []
        minimo = _minimo_do_bloco(dados.get("IdBloco"))

        # Aberto e retornado recebem documento novo; disponibilizado, o SEI recusa a inclusão. O botão
        # de disponibilidade do modal segue o mesmo estado: aberto ou retornado disponibiliza, disponibilizado cancela.
        recebe_documentos = estado in ("A", "R")

        if recebe_documentos:
            operacao = "disponibilizar"
        elif estado == "D":
            operacao = "cancelar_disponibilizacao"
        else:
            operacao = None

        if tipo == "A":
            tipo_rotulo = "Assinatura"
        elif tipo == "R":
            tipo_rotulo = "Reunião"
        elif tipo == "I":
            tipo_rotulo = "Interno"
        else:
            tipo_rotulo = tipo

        if estado == "A":
            estado_rotulo = "Aberto"
        elif estado == "D":
            estado_rotulo = "Disponibilizado"
        elif estado == "B":
            estado_rotulo = "Recebido"
        elif estado == "R":
            estado_rotulo = "Retornado"
        elif estado == "C":
            estado_rotulo = "Concluído"
        else:
            estado_rotulo = estado

        return {
            "status": "success",
            "bloco": {
                "id": dados.get("IdBloco"),
                "descricao": dados.get("Descricao") or "",
                "tipo": tipo_rotulo,
                "estado": estado,
                "estado_rotulo": estado_rotulo,
                "recebe_documentos": recebe_documentos,
                "operacao": operacao,
                "unidade": (dados.get("Unidade") or {}).get("Sigla") or "",
                "unidades_disponibilizacao": [
                    unidade.get("Sigla") for unidade in dados.get("UnidadesDisponibilizacao") or [] if unidade
                ],
                "usuario_atribuicao": (dados.get("UsuarioAtribuicao") or {}).get("Nome") or "",
                "total_documentos": len(protocolos),
                "assinados": sum(1 for protocolo in protocolos if len(protocolo.get("Assinaturas") or []) >= minimo),
            },
        }

    except Exception as e:
        logging.error(f"Erro ao consultar o bloco {id_bloco}: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível consultar o bloco {id_bloco} no SEI: {e}"}

def alterar_disponibilizacao_bloco_service(id_bloco, operacao):
    """
    Disponibiliza o bloco para as unidades configuradas nele no SEI, ou cancela a disponibilização
    para que ele volte a receber concessões. Devolve o resumo atualizado para o modal se redesenhar.
    """

    try:
        if operacao == "disponibilizar":
            requisicao, acao, feito = requisicao_disponibilizar_bloco, "disponibilização do bloco", "Bloco disponibilizado."

        elif operacao == "cancelar_disponibilizacao":
            requisicao = requisicao_cancelar_disponibilizacao_bloco
            acao, feito = "operação de cancelar a disponibilização", "Disponibilização cancelada."

        else:
            return {"status": "error", "message": "Operação inválida."}

        try:
            _dados_do_sei(requisicao("06630", id_bloco), acao)

        except Exception as e:
            logging.error(f"Erro no bloco {id_bloco} ({acao}): {e}\n{traceback.format_exc()}")
            return {"status": "error", "message": str(e)}

        # A operação já foi feita: se a releitura falhar, o modal só não se redesenha.
        return {"status": "success", "message": feito, "bloco": consultar_bloco_service(id_bloco).get("bloco")}

    except Exception as e:
        logging.error(f"Erro ao alterar a disponibilização do bloco: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao alterar a disponibilização do bloco."}

def retirar_assinados_do_bloco_service(id_bloco):
    """
    Retira do bloco todos os documentos que já têm as assinaturas mínimas, como os que ficaram presos quando
    a retirada da verificação falhou. Bloco disponibilizado é tratado em _retirar_do_bloco. Devolve o resumo
    atualizado para o modal se redesenhar, também quando parte das retiradas falha.
    """

    try:
        protocolos = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco").get("Protocolos") or []
        minimo = _minimo_do_bloco(id_bloco)

        # Mesma conta do "assinados" do resumo do bloco, que é o número que o botão mostra.
        assinados = [
            protocolo["ProtocoloFormatado"]
            for protocolo in protocolos
            if protocolo.get("ProtocoloFormatado") and len(protocolo.get("Assinaturas") or []) >= minimo
        ]

        if not assinados:
            return {"status": "success", "message": "Nenhum documento assinado no bloco.", "bloco": consultar_bloco_service(id_bloco).get("bloco")}

        falhas, aviso = _retirar_do_bloco(id_bloco, assinados)

    except Exception as e:
        logging.error(f"Erro ao retirar os documentos assinados do bloco {id_bloco}: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}

    retirados = len(assinados) - len(falhas)
    partes = [f"{retirados} documento{'s' if retirados != 1 else ''} retirado{'s' if retirados != 1 else ''} do bloco."]
    partes += [f"{documento} não saiu: {motivo}" for documento, motivo in falhas.items()]
    partes += [aviso] if aviso else []

    return {
        "status": "error" if falhas or aviso else "success",
        "message": " ".join(partes),
        "bloco": consultar_bloco_service(id_bloco).get("bloco"),
    }

# =================================================================================================================================================================
# Edição e exclusão de parcelas
# =================================================================================================================================================================

def _apagar_documento_da_parcela(afetada, documento, usuario_id):
    """
    Apaga no SEI um documento da esteira de uma parcela afetada e grava a parcela sem ele na hora: se o próximo falhar, a
    esteira não fica apontando para um documento que já não existe. Devolve {tipo, documento, operacao}, com a operação
    "excluido", "cancelado" ou "inexistente".
    """

    numero = documento["documento"]

    try:
        dados = _dados_do_sei(
            requisicao_consultar_documento("06630", numero, sinRetornarBlocos="S"), f"consulta do documento {numero}"
        )

    except RuntimeError as e:
        # "Unidade não encontrada" seria a SUFOP, não o documento: esse erro segue adiante.
        texto = str(e).lower()

        if "não encontrad" not in texto or "unidade" in texto:
            raise

        dados = None

    # O documento que o SEI já não encontra foi apagado à mão, e não impede a alteração da parcela.
    operacao = "inexistente"

    if dados is not None:
        # Sai dos blocos da esteira em que estiver e é excluído.
        avisos = _tirar_dos_blocos_da_esteira(numero, dados.get("Blocos"))

        try:
            _dados_do_sei(requisicao_excluir_documento("06630", numero), f"exclusão do documento {numero}")
            operacao = "excluido"

        except RuntimeError as e:
            # O SEI recusa excluir o documento assinado, por exemplo: ele é cancelado.
            logging.warning(f"O SEI não excluiu o documento {numero}, que vai ser cancelado: {e}")

            try:
                _dados_do_sei(
                    requisicao_cancelar_documento("06630", numero, "Parcela de férias alterada/excluída no Portal SGDP"),
                    f"operação de cancelar o documento {numero}",
                )
                operacao = "cancelado"

            except RuntimeError as erro:
                # Os avisos da retirada explicam a recusa quando o documento ficou preso num bloco.
                raise RuntimeError(f"O SEI não excluiu nem cancelou o documento {numero}: {erro} {' '.join(avisos)}".strip()) from erro

    logging.info(
        f"Documento da esteira de férias apagado no SEI. parcela={afetada['id']}, tipo={documento['tipo']}, "
        f"documento={numero}, operacao={operacao}, usuario_id={usuario_id}"
    )

    # Grava a parcela sem o documento. Sem a concessão, a esteira volta ao início; sem só o despacho, volta para gerar
    # outro. O documento entra no histórico `documentos_apagados`.
    releitura = listar_automacoes_service(ids=[afetada["id"]])
    solicitacao = next(
        (item for item in releitura.get("solicitacoes") or [] if item.get("id") == afetada["id"]), None
    ) if releitura.get("status") == "success" else None

    if not solicitacao:
        raise RuntimeError(f"O documento {numero} saiu do SEI, mas a parcela não foi relida para registrar isso.")

    automacoes = solicitacao.get("automacoes") or {}
    status_atual = status_da_automacao(automacoes)

    # Sai todo campo que cita o documento: na importada do Access, a concessão e o despacho são o mesmo.
    campos = [
        campo for campo in ("concessao", "despacho")
        if str((automacoes.get(campo) or {}).get("documento") or "").strip() == numero
    ]

    novas = {
        **automacoes,
        "status": status_atual,
        **{campo: None for campo in campos},
        "documentos_apagados": [
            *(automacoes.get("documentos_apagados") or []),
            {
                "tipo": documento["tipo"],
                "documento": numero,
                "operacao": operacao,
                "em": datetime.now().isoformat(timespec="seconds"),
                "usuario_id": usuario_id,
            },
        ],
    }

    if "concessao" in campos:
        novas.update(status="aguardando_concessao", despacho=None, encaminhamento=None)

    elif "despacho" in campos:
        novas.update(status="aguardando_despacho", encaminhamento=None)

    salvo = salvar_automacao_service(afetada["id"], status_atual, novas, usuario_id)

    if salvo["status"] != "success":
        raise RuntimeError(f"O documento {numero} saiu do SEI, mas a parcela não foi atualizada: {salvo.get('message') or ''}".strip())

    return {**documento, "operacao": operacao}

def _descrever_apagados(apagados):
    """Os documentos que saíram do SEI, como as mensagens da tela mostram: "despacho 456 excluído, concessão 123 cancelada"."""

    partes = []

    for apagado in apagados:
        nome, artigo, _ = _documento_da_etapa(apagado["tipo"])

        if apagado["operacao"] == "excluido":
            situacao = f"excluíd{artigo}"
        elif apagado["operacao"] == "cancelado":
            situacao = f"cancelad{artigo}"
        else:
            situacao = "que já não existia no SEI"

        partes.append(f"{nome} {apagado['documento']} {situacao}")

    return ", ".join(partes)

def alterar_parcelas_service(operacao, dados, usuario_id):
    """
    Edita ("editar", o período inteiro) ou exclui ("excluir", {"ids": [...]}) parcelas pela consulta de férias, apagando
    antes, no SEI, os documentos da esteira das parcelas que mudam: a excluída, a que muda de data e a renumerada, porque a
    concessão traz "Nª parcela".

    1. A API confere a operação sem gravar (`simular`) e devolve as parcelas afetadas, com os documentos de cada uma.
    2. Com documento a apagar e sem `confirmado`, devolve "confirmar" e a lista, para a tela pedir a confirmação.
    3. Apaga cada documento e grava a parcela sem ele. Na primeira falha, para: a operação não é gravada, e o que já
       saiu do SEI fica registrado na parcela, que volta à etapa certa.
    4. Grava a operação na API, que reinicia a esteira das parcelas afetadas.
    """

    try:
        confirmado = bool(dados.get("confirmado"))
        dados = {chave: valor for chave, valor in dados.items() if chave != "confirmado"}
        nome_da_operacao = "A exclusão" if operacao == "excluir" else "A alteração"

        def gravar(simular):
            if operacao == "excluir":
                return excluir_ferias_service(dados["ids"], usuario_id, simular)

            return editar_ferias_service({**dados, "simular": simular}, usuario_id)

        simulacao = gravar(True)

        if simulacao.get("status") != "success":
            return simulacao

        com_documentos = [afetada for afetada in simulacao.get("afetadas") or [] if afetada.get("documentos")]

        # Pede a confirmação com os documentos que vão sair do SEI, parcela a parcela, e o que acontece com a esteira.
        if com_documentos and not confirmado:
            linhas = [
                f"• {afetada['parcela']}ª parcela, {afetada['inicio_gozo']} a {afetada['fim_gozo']} ({afetada['motivo']}): "
                + " e ".join(f"{_documento_da_etapa(documento['tipo'])[0]} {documento['documento']}" for documento in afetada["documentos"])
                for afetada in com_documentos
            ]

            return {
                "status": "confirmar",
                "message": (
                    "Estes documentos da esteira vão sair do SEI: excluídos ou, se o SEI não deixar, cancelados.\n\n"
                    + "\n".join(linhas)
                    + "\n\nAs parcelas que continuam no período voltam ao início da esteira. Continuar?"
                ),
            }

        apagados = []

        try:
            for afetada in com_documentos:
                # Excluir ou cancelar documento exige o processo aberto na SUFOP.
                _garantir_aberto_na_sufop(afetada["processo"])

                # Na ordem que a API mandou: o despacho antes da concessão, que ele cita.
                for documento in afetada["documentos"]:
                    apagados.append(_apagar_documento_da_parcela(afetada, documento, usuario_id))

        except Exception as e:
            logging.error(f"Erro ao apagar no SEI os documentos da esteira de férias: {e}\n{traceback.format_exc()}")
            ja_sairam = (
                f" Já saíram do SEI: {_descrever_apagados(apagados)}; a esteira dessas parcelas voltou para a etapa que gera o documento apagado."
                if apagados else ""
            )
            return {"status": "error", "message": f"{e} {nome_da_operacao} não foi gravada.{ja_sairam}"}

        resultado = gravar(False)

        if apagados:
            sairam = _descrever_apagados(apagados)

            # Os documentos já saíram mesmo que a gravação falhe: as parcelas voltaram ao início da esteira.
            if resultado.get("status") == "success":
                resultado = {**resultado, "message": f"{resultado.get('message') or ''} No SEI: {sairam}.".strip()}
            else:
                resultado = {**resultado, "message": f"{resultado.get('message') or ''} Já saíram do SEI: {sairam}.".strip()}

        return resultado

    except Exception as e:
        logging.error(f"Erro ao alterar as parcelas de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao alterar as parcelas."}
