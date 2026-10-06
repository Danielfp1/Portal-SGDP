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
from app.services.sistema_de_ferias.sistema_de_ferias import listar_automacoes_service, salvar_automacao_service
from app.utils.exceptions import ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.rhnet_utils import acessar_rhnet, lancar_gozo_ferias
from app.utils.sei_API_utils import (
    requisicao_cancelar_disponibilizacao_bloco,
    requisicao_consultar_bloco,
    requisicao_consultar_documento,
    requisicao_disponibilizar_bloco,
    requisicao_incluir_despacho,
    requisicao_incluir_documento_bloco,
    requisicao_incluir_documento_generico_sei,
    requisicao_retirar_documento_bloco,
)
from app.utils.selenium_utils import iniciar_chrome

# =================================================================================================================================================================
# Auxiliares
# =================================================================================================================================================================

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

def _motivo_do_sei(resposta):
    """
    Motivo que o SEI deu para recusar a operação. A API devolve em `message` só um texto genérico ("Erro ao
    retirar documento do bloco.") e o motivo do SEI no fim do `traceback`, na linha da falha do zeep.
    """

    linhas = [linha.strip() for linha in str(resposta.get("traceback") or "").splitlines() if linha.strip()]

    # A falha do SEI chega como zeep.exceptions.Fault e pode ocupar mais de uma linha; sem ela, a última linha
    # é a exceção que a API pegou.
    for indice in range(len(linhas) - 1, -1, -1):
        if "Fault:" in linhas[indice]:
            return " ".join(linhas[indice:]).split("Fault:", 1)[1].strip()

    return linhas[-1] if linhas else ""

def _dados_do_sei(response, acao):
    """Valida a resposta da API do SEI e devolve o bloco `data`. Na falha, a mensagem traz o motivo do SEI."""

    try:
        resposta = response.json() if response.content else {}

    except ValueError as erro:
        # Página de erro em HTML (rota fora do ar, proxy) no lugar do JSON da API.
        raise RuntimeError(f"A API do SEI não respondeu à {acao} (erro {response.status_code}).") from erro

    if str(resposta.get("status", "")).lower() not in ("success", "sucesso"):
        mensagem = resposta.get("message") or f"A API do SEI não concluiu a {acao}."
        raise RuntimeError(f"{mensagem} {_motivo_do_sei(resposta)}".strip())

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

    elif status == "aguardando_rhnet":
        return "aguardando rhnet"

    elif status == "aguardando_informativo":
        return "aguardando informativo"

    elif status == "aguardando_assinatura_despacho":
        return "aguardando assinatura despacho"

    elif status == "concluido":
        return "concluído"

    return status

def referencia_padrao(referencias, folha_aberta=None):
    """
    Referência em que a tela de automações abre: a da folha aberta, quando ela tem parcelas na esteira; senão, a
    mais próxima dela, e no empate a posterior. Sem a folha aberta (API que ainda não manda o campo), conta a
    partir do mês atual.

    Args:
        referencias (list[str]): as referências da esteira, em "MM/AAAA".
        folha_aberta (str | None): a folha aberta hoje, em "MM/AAAA", como vem da API.

    Returns:
        str | None: a referência escolhida, ou None quando a esteira não tem nenhuma.
    """

    def mes_de(referencia):
        # "10/2026" vira um número só (ano * 12 + mês - 1), a mesma conta da API.
        mes, ano = referencia.split("/")
        return int(ano) * 12 + int(mes) - 1

    hoje = datetime.now()
    alvo = mes_de(folha_aberta) if folha_aberta else hoje.year * 12 + hoje.month - 1

    # Menor distância até a folha aberta; no empate, False (posterior) vem antes de True (anterior).
    return min(referencias, key=lambda referencia: (abs(mes_de(referencia) - alvo), mes_de(referencia) < alvo), default=None)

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

    Levanta erro quando nada chegou a ser retirado (bloco ou cancelamento que falham).

    Returns:
        tuple[dict, str | None]: {documento: motivo} das retiradas que falharam, e o aviso de quando o bloco não
        pôde ser disponibilizado de novo.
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

# =================================================================================================================================================================
# Montagem dos documentos do SEI (concessão e despacho)
# =================================================================================================================================================================

def preencher_modelo(arquivo, nome, valores):
    """
    Lê o modelo e troca cada @placeholder@ pelo valor, escapado para não quebrar o HTML. O valor que já é
    HTML pronto, como o link para outro documento do SEI, vem como Markup e entra sem escapar.

    Args:
        arquivo (str): nome do arquivo na pasta de modelos em Z:.
        nome (str): o documento já com a contração, para as mensagens ("da concessão", "do despacho").
        valores (dict): valor de cada placeholder, pela chave sem as arrobas.

    Returns:
        str: HTML do modelo preenchido.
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
        # documento, nunca dentro de atributo; o href do link já sai escapado de _link_sei.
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
    Barra o documento quando falta algum dado da parcela, em vez de gravar "None" ou um campo vazio no SEI.

    Args:
        solicitacao (dict): a linha da esteira, como vem de listar_automacoes_service.
        campos (tuple): pares (campo da linha, rótulo usado na mensagem de erro).
        nome (str): o documento já com o artigo, para a mensagem ("a concessão", "o despacho").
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

def _link_sei(numero, link):
    """
    Número de um documento do SEI como link para ele, como na Gratificação de Formação Avançada: o
    LinkAcesso que a API do SEI devolve, aberto numa aba nova. O format do Markup escapa o link e o número.
    """

    return Markup('<a target="_blank" rel="noopener noreferrer" href="{}">{}</a>').format(link, numero)

def _lei_do_tipo_de_cargo(tipo_grupo_cargo):
    """Escolhe a lei citada no documento a partir do tipo do grupo de cargo do servidor."""

    # Minúsculas e sem acento, para comparar com o texto livre que vem do RHNet.
    decomposto = unicodedata.normalize("NFD", str(tipo_grupo_cargo or "").strip())
    tipo = "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()

    if "contrato temporario" in tipo:
        return 'art. 10, IV, alínea "c", da Lei n.º 20.918, de 21 de dezembro de 2020'

    elif "comiss" in tipo:
        return "art. 128, da Lei n.º 20.756, de 28 de janeiro de 2020"

    elif "efetivo" in tipo:
        return "art. 118, da Lei n.º 13.909, de 25 de setembro de 2001"

    # Sem saber o tipo não dá para citar a lei, e citar a errada invalida a concessão.
    raise RuntimeError(
        f"Não foi possível identificar a lei aplicável: o grupo de cargo do servidor está como "
        f"\"{tipo_grupo_cargo or '—'}\". Corrija o cargo no RHNet e gere a concessão novamente."
    )

def _ordinal_da_parcela(parcela):
    """Texto da linha "Parcela" do documento: 1 vira "1ª parcela"."""

    numero = str(parcela or "").strip()

    if not numero.isdigit():
        raise RuntimeError(
            f"Parcela inválida no cadastro das férias: \"{parcela}\". Esperado o número da parcela."
        )

    return f"{int(numero)}ª parcela"

def montar_corpo_concessao_ferias(solicitacao):
    """
    Monta o corpo do documento de concessão de férias de uma parcela.

    Lê o modelo em Z:, escolhe a lei pelo tipo do grupo de cargo do servidor e preenche os dados da
    parcela. Qualquer inconsistência vira erro, que a esteira registra na
    tela sem avançar o status — assim nenhum documento incompleto entra no processo.

    Args:
        solicitacao (dict): a linha da esteira, como vem de listar_automacoes_service.

    Returns:
        str: HTML da seção "Corpo do Texto" do documento.
    """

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

    # As datas já chegam da API em dd/mm/aaaa e o CPF já vem mascarado.
    valores = {
        "cpf": solicitacao.get("cpf"),
        "nome_completo": solicitacao.get("nome"),
        "cargo": solicitacao.get("cargo"),
        "vinculo": solicitacao.get("vinculo"),
        "lotacao": solicitacao.get("lotacao"),
        "lei": _lei_do_tipo_de_cargo(solicitacao.get("tipo_grupo_cargo")),
        "quantia_dias": solicitacao.get("dias"),
        "inicio_aquisitivo": solicitacao.get("inicio_aquisitivo"),
        "fim_aquisitivo": solicitacao.get("fim_aquisitivo"),
        "status_parcela": _ordinal_da_parcela(solicitacao.get("parcela")),
        "inicio_usufruto": solicitacao.get("inicio_gozo"),
        "fim_usufruto": solicitacao.get("fim_gozo"),
    }

    # Modelo oficial da concessão, na pasta de modelos em Z:.
    return preencher_modelo("corpoTexto_Concessao-Ferias.html", "da concessão", valores)

def montar_corpo_despacho_ferias(solicitacao, documento_concessao, link_concessao):
    """
    Monta o corpo do despacho conclusivo de férias de uma parcela: identifica o servidor, cita a concessão
    assinada e encaminha à lotação dele. O nome e o cargo de quem assina já estão fixos no modelo em Z:.

    Args:
        solicitacao (dict): a linha da esteira, como vem de listar_automacoes_service.
        documento_concessao (str): número SEI da concessão assinada, citado duas vezes no despacho.
        link_concessao (str): LinkAcesso da concessão no SEI: o número vira link para ela.

    Returns:
        str: HTML da seção "Corpo do Texto" do despacho.
    """

    _exigir_dados(solicitacao, (
        ("nome", "nome do servidor"),
        ("cpf", "CPF"),
        ("cargo", "cargo"),
        ("lotacao", "lotação"),
    ), "o despacho")

    # Mesmos nomes de placeholder do modelo da concessão; o CPF já vem mascarado da API. O número da
    # concessão entra como link, dentro do <b> que o modelo põe em volta.
    valores = {
        "nome_completo": solicitacao.get("nome"),
        "cpf": solicitacao.get("cpf"),
        "cargo": solicitacao.get("cargo"),
        "lotacao": solicitacao.get("lotacao"),
        "documento_concessao": _link_sei(documento_concessao, link_concessao),
    }

    # Modelo oficial do despacho conclusivo, na pasta de modelos em Z:.
    return preencher_modelo("corpoTexto_Despacho_Conclusivo-Ferias.html", "do despacho", valores)

# =================================================================================================================================================================
# Execução de cada etapa
# =================================================================================================================================================================

def _gerar_no_bloco(campo, solicitacao, automacoes, opcoes, incluir):
    """
    Passo comum da concessão e do despacho: inclui o documento no processo, pela API do SEI, e o põe
    no bloco de assinatura escolhido na tela. `incluir` chama a API e devolve a resposta; só roda
    quando o documento ainda não existe, porque a nova tentativa de quem já o tem no processo mas
    não entrou no bloco reaproveita o documento em vez de gerar um segundo.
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

    gerado = {"documento": documento, "link": link}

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
    Passo comum das duas verificações: confere no SEI se o documento já tem as assinaturas mínimas,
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

    # Só sai dos blocos da tela e do que a esteira gravou, e só dos que ainda o têm: documento já retirado à
    # mão não gera aviso. O SEI devolve o IdBloco como texto, por isso a comparação é por texto.
    da_esteira = {str(bloco["id"]) for bloco in blocos_de_assinatura()} | ({str(registro["bloco"])} if registro.get("bloco") else set())
    blocos = sorted({str(bloco.get("IdBloco")) for bloco in dados.get("Blocos") or []} & da_esteira)

    # A assinatura é o que importa: se a retirada falhar, a esteira segue e a célula mostra o aviso com o motivo do SEI.
    avisos = []

    for id_bloco in blocos:
        try:
            falhas, aviso = _retirar_do_bloco(id_bloco, [documento])
            avisos += [f"Não saiu do bloco {id_bloco}: {motivo}" for motivo in falhas.values()]
            avisos += [aviso] if aviso else []

        except Exception as e:
            logging.warning(f"{nome.capitalize()} {documento} assinad{artigo}, mas não saiu do bloco {id_bloco}: {e}")
            avisos.append(f"Não saiu do bloco {id_bloco}: {e}")

    if avisos:
        extras["aviso"] = " ".join(avisos)

    return f"Assinad{artigo}", extras

def _executar_concessao(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o documento de concessão das férias e o põe no bloco de assinatura, onde as
    unidades superiores colhem as assinaturas.
    """

    def incluir():
        # O texto é o modelo oficial mantido em Z:; a lei citada sai do tipo do grupo de cargo do servidor.
        return requisicao_incluir_documento_generico_sei(
            "06630",
            solicitacao.get("processo"),
            14174,  # Tipo "Concessão de Férias" no SEI.
            ConteudoSecoes=[
                {"Nome": "Corpo do Texto", "Conteudo": montar_corpo_concessao_ferias(solicitacao)},
                {"Nome": "Data do documento", "Conteudo": ""},
                {"Nome": "Rodapé", "Conteudo": ""},
            ],
        )

    return _gerar_no_bloco("concessao", solicitacao, automacoes, opcoes, incluir)

def _executar_verificacao(solicitacao, automacoes, usuario_id, opcoes):
    """Confere as assinaturas da concessão, colhidas pelas unidades superiores, e a retira do bloco."""

    return _verificar_assinaturas("concessao", automacoes, usuario_id)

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

def _executar_despacho(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o despacho conclusivo, que cita a concessão assinada, e o põe no bloco de
    assinatura para a Gerente de Folha assinar.
    """

    def incluir():
        # O texto é o modelo oficial mantido em Z:, com os dados do servidor e o número da concessão assinada.
        concessao = automacoes.get("concessao") or {}
        documento_concessao = concessao.get("documento")

        if not str(documento_concessao or "").strip():
            raise RuntimeError("Concessão sem o número do documento: confira o processo no SEI.")

        # O link da concessão foi gravado quando ela foi gerada; a concessão de antes disso o busca no SEI.
        link_concessao = concessao.get("link") or _dados_do_sei(
            requisicao_consultar_documento("06630", documento_concessao), "consulta da concessão"
        ).get("LinkAcesso")

        if not link_concessao:
            raise RuntimeError(f"O SEI não devolveu o link da concessão {documento_concessao}: confira o documento no processo.")

        corpo = montar_corpo_despacho_ferias(solicitacao, documento_concessao, link_concessao)

        # O 4º argumento é a seção "Endereçamento-assunto" do despacho; o corpo vem do modelo em Z:.
        return requisicao_incluir_despacho(
            "06630",
            solicitacao.get("processo"),
            solicitacao.get("nome"),
            '<p class="Texto_Alinhado_Esquerda"><b>Assunto: Requerimento de férias.</b></p>',
            corpo,
            "",
        )

    return _gerar_no_bloco("despacho", solicitacao, automacoes, opcoes, incluir)

def _executar_verificacao_despacho(solicitacao, automacoes, usuario_id, opcoes):
    """
    Confere a assinatura do despacho e o retira do bloco. É a última etapa: assinado o despacho, a
    esteira conclui.
    """

    return _verificar_assinaturas("despacho", automacoes, usuario_id)

# =================================================================================================================================================================
# Services
# =================================================================================================================================================================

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
            # O mesmo botão confere a assinatura da concessão e a do despacho: o status da linha decide qual.
            "exige": ["aguardando_assinatura_concessao", "aguardando_assinatura_despacho"],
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
            "exige": ["aguardando_informativo"],
            "rotulo": "Gerar despacho",
            "verbo": "Gerar o despacho",
            "exige_bloco": True,
            "lote": False,
        },
    }

def automacao_inicial(usuario_id):
    """Esqueleto do JSON gravado em `automacoes` na primeira etapa executada, para a parcela que ainda não tem o campo."""

    return {
        "status": "aguardando_concessao",
        "inicio": {
            "iniciada_em": datetime.now().isoformat(timespec="seconds"),
            "usuario_id": usuario_id,
        },
        "concessao": None,
        "rhnet": None,
        "despacho": None,
    }

def executar_etapas_service(acao, ids, usuario_id, opcoes=None):
    """
    Executa a etapa em cada solicitação do lote e devolve um resultado por solicitação.

    A etapa do RHNet abre um Chrome só para o lote inteiro, porque o login no Expresso é o que mais
    demora, e passa o driver adiante em `opcoes`. As demais falam com a API do SEI, uma a uma.

    O lote roda na ordem da esteira, que a API devolve, e não na da tela, que o usuário ordena pela coluna
    que quiser: em cada vínculo, o período aquisitivo mais antigo vem antes, porque o RHNet só abre o
    período seguinte quando o anterior completa os 30 dias.
    """

    opcoes = opcoes or {}

    if not etapas_da_tela().get(acao, {}).get("lote"):
        return [executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes) for solicitacao_id in ids]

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

            return [executar_etapa_service(acao, solicitacao_id, usuario_id, {**opcoes, "driver": driver}) for solicitacao_id in ids]

    except Exception as e:

        # O Chrome que não abre e o login que falha derrubam o lote inteiro, não uma parcela: todas
        # recebem o mesmo motivo, em vez de a tela mostrar só um erro genérico de servidor.
        logging.error(f"Erro ao abrir o RHNet para a esteira de férias: {e}\n{traceback.format_exc()}")

        return [
            {"id": solicitacao_id, "resultado": "erro", "mensagem": str(e), "automacoes": None, "status": None, "rotulo": ""}
            for solicitacao_id in ids
        ]

def executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes=None):
    """
    Executa uma etapa em uma solicitação e devolve o resultado para a tela.

    Relê o registro na API antes de agir e decide a etapa aqui, sem confiar no que o navegador
    enviou. O resultado é "sucesso", "erro", "pendente" (a etapa ainda depende de algo de fora,
    como as assinaturas) ou "ignorado" (quando o registro está em outra etapa).

    `opcoes` leva o que a tela escolheu para a etapa, como o bloco de
    assinatura da concessão, já validado pela rota.
    """

    resposta = {"id": solicitacao_id, "resultado": "erro", "mensagem": "", "automacoes": None, "status": None, "rotulo": ""}

    dados = listar_automacoes_service(ids=[solicitacao_id])

    if dados["status"] != "success":
        resposta["mensagem"] = dados.get("message") or "Não foi possível reler o registro."
        return resposta

    solicitacao = next((item for item in dados.get("solicitacoes") or [] if item.get("id") == solicitacao_id), None)

    if not solicitacao:
        return {**resposta, "resultado": "ignorado", "mensagem": "registro não está mais na esteira"}

    # Parcela ainda pendente entra na esteira agora: nasce com o esqueleto, na etapa inicial. O que o
    # cadastro já gravou no JSON, como a marca de extemporânea, fica por cima do esqueleto.
    automacoes = {**automacao_inicial(usuario_id), **(solicitacao.get("automacoes") or {})}
    status_atual = status_da_automacao(automacoes)
    resposta.update({"automacoes": automacoes, "status": status_atual, "rotulo": rotulo_da_etapa(status_atual)})

    # Cada etapa tem o status que exige, o campo que grava no JSON e o status para onde leva. O botão
    # "Verificar assinatura" age em duas delas (a da concessão e a do despacho): o status decide qual roda.
    if acao == "concessao" and status_atual == "aguardando_concessao":
        campo, mesclar, proximo, executar = "concessao", False, "aguardando_assinatura_concessao", _executar_concessao

    elif acao == "verificar" and status_atual == "aguardando_assinatura_concessao":
        campo, mesclar, proximo, executar = "concessao", True, "aguardando_rhnet", _executar_verificacao

    elif acao == "rhnet" and status_atual == "aguardando_rhnet":
        # A parcela importada do Access já tem o despacho concessivo: o lançamento no RHNet encerra a esteira.
        proximo = "concluido" if automacoes.get("importacao") else "aguardando_informativo"
        campo, mesclar, executar = "rhnet", False, _executar_rhnet

    elif acao == "despacho" and status_atual == "aguardando_informativo":
        campo, mesclar, proximo, executar = "despacho", False, "aguardando_assinatura_despacho", _executar_despacho

    elif acao == "verificar" and status_atual == "aguardando_assinatura_despacho":
        campo, mesclar, proximo, executar = "despacho", True, "concluido", _executar_verificacao_despacho

    else:
        return {**resposta, "resultado": "ignorado", "mensagem": f"está em \"{rotulo_da_etapa(status_atual)}\""}

    try:
        mensagem, extras = executar(solicitacao, automacoes, usuario_id, opcoes or {})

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

    # A etapa rodou, mas o registro não pôde ser gravado: avisa em vez de dar sucesso.
    if salvo["status"] != "success":
        return {**resposta, "mensagem": f"{mensagem}, mas o resultado não foi salvo: {salvo.get('message') or ''}".strip()}

    return {
        **resposta,
        "resultado": "sucesso",
        "mensagem": mensagem,
        "automacoes": novas,
        "status": proximo,
        "rotulo": rotulo_da_etapa(proximo),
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
        logging.error(f"Erro na {acao} {id_bloco}: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}

    # A operação já foi feita: se a releitura falhar, o modal só não se redesenha.
    return {"status": "success", "message": feito, "bloco": consultar_bloco_service(id_bloco).get("bloco")}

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
