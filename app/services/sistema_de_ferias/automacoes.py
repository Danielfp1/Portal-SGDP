# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import re
import traceback
import unicodedata
from datetime import datetime

# Imports locais
from app.services.sistema_de_ferias.sistema_de_ferias import listar_automacoes_service, salvar_automacao_service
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

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

UNIDADE_SEI = "06630"  # Código da SUFOP na API do SEI. Também é a unidade que gerou os blocos de assinatura.

ID_SERIE_CONCESSAO = 14174  # Tipo "Concessão de Férias" no SEI.

# Status inicial da esteira, também usado para quem ainda não tem o campo `automacoes`.
STATUS_INICIAL = "aguardando_concessao"

# Rótulos de exibição dos status, usados pela rota e pelo template.
ROTULOS = {
    "aguardando_concessao": "aguardando concessão",
    "aguardando_assinatura_concessao": "aguardando assinatura concessão",
    "aguardando_rhnet": "aguardando rhnet",
    "aguardando_informativo": "aguardando informativo",
    "aguardando_assinatura_despacho": "aguardando assinatura despacho",
    "concluido": "concluído",
}

# Documentos que a esteira gera e põe no bloco de assinatura, pelo campo da etapa no JSON.
# `artigo` concorda as mensagens ("gerada a concessão", "gerado o despacho"), `anotacao` identifica o
# documento no bloco e `assinaturas_minimas` é o que ele precisa ter para a esteira seguir: a
# concessão passa pelas unidades superiores, o despacho só pela Gerente de Folha.
DOCUMENTOS = {
    "concessao": {"nome": "concessão", "artigo": "a", "anotacao": "Concessão de férias", "assinaturas_minimas": 2},
    "despacho": {"nome": "despacho", "artigo": "o", "anotacao": "Despacho de férias", "assinaturas_minimas": 1},
}

# Blocos de assinatura oferecidos no select da tela. O SEI não tem operação que liste os blocos de
# uma unidade, então a lista fica aqui: um bloco novo é uma linha a mais. `documento` diz o que o
# bloco recebe, para o modal do bloco contar os já assinados.
BLOCOS = [
    {"id": 1927078, "descricao": "Concessão de férias", "documento": "concessao"},
    {"id": 1544038, "descricao": "Tânia assinar SUFOP - FÉRIAS", "documento": "despacho"},
]

# Pasta dos modelos oficiais dos documentos do SEI. Fica em Z: para a equipe ajustar o texto sem
# passar por deploy, como os demais documentos gerados pelo Portal.
PASTA_MODELOS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"

# Modelo oficial da concessão, na pasta de modelos em Z:.
TEMPLATE_CONCESSAO_FERIAS = "corpoTexto_Concessao-Ferias.html"

# Modelo oficial do despacho conclusivo, na pasta de modelos em Z:. O nome e o cargo de quem assina
# já estão fixos nele.
TEMPLATE_DESPACHO_FERIAS = "corpoTexto_Despacho_Conclusivo-Ferias.html"

# Sobra de placeholder é documento com buraco: o modelo pode ganhar um campo que o código ainda não
# preenche, e isso precisa parar a etapa em vez de chegar assinado no processo.
PLACEHOLDER_RESTANTE = re.compile(r"@[a-zA-Z_]+@")

# Lei citada no documento, conforme o tipo do grupo de cargo (SGDP_CARGOS_GRUPOS.tipo). A coluna é
# texto livre vindo do RHNet, então a chave é um trecho já normalizado e a ordem importa: "contrato
# temporário" é testado antes de "efetivo" para um contrato não cair na regra do efetivo.
LEIS_POR_TIPO_DE_CARGO = (
    ("contrato temporario", 'art. 10, IV, alínea "c", da Lei n.º 20.918, de 21 de dezembro de 2020'),
    ("comiss", "art. 128, da Lei n.º 20.756, de 28 de janeiro de 2020"),
    ("efetivo", "art. 118, da Lei n.º 13.909, de 25 de setembro de 2001"),
)

# Campos da solicitação que o documento exige, com o nome usado na mensagem de erro.
CAMPOS_OBRIGATORIOS = (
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
)

# Rótulos dos códigos de tipo e de estado que o consultarBloco devolve.
TIPOS_BLOCO = {"A": "Assinatura", "R": "Reunião", "I": "Interno"}
ESTADOS_BLOCO = {"A": "Aberto", "D": "Disponibilizado", "B": "Recebido", "R": "Retornado", "C": "Concluído"}

# Estados em que o bloco aceita documento novo: disponibilizado, o SEI recusa a inclusão.
ESTADOS_QUE_RECEBEM = ("A", "R")

# Botões de disponibilidade do modal do bloco: a requisição de cada um e o texto das mensagens.
OPERACOES_BLOCO = {
    "disponibilizar": {
        "requisicao": requisicao_disponibilizar_bloco,
        "acao": "disponibilização do bloco",
        "feito": "Bloco disponibilizado.",
    },
    "cancelar_disponibilizacao": {
        "requisicao": requisicao_cancelar_disponibilizacao_bloco,
        "acao": "operação de cancelar a disponibilização",
        "feito": "Disponibilização cancelada.",
    },
}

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

class MontagemDocumentoFeriasError(Exception):
    """Erro ao montar o corpo de um documento de férias (concessão, despacho) a partir do modelo."""

def _dados_do_sei(response, acao):
    """Valida a resposta da API do SEI e devolve o bloco `data`."""

    resposta = response.json() if response.content else {}

    if str(resposta.get("status", "")).lower() not in ("success", "sucesso"):
        raise RuntimeError(resposta.get("message") or f"A API do SEI não concluiu a {acao}.")

    return resposta.get("data") or {}

def status_da_automacao(automacoes):
    """Status da esteira; quem ainda não tem o campo entra no primeiro passo."""

    return (automacoes or {}).get("status") or STATUS_INICIAL

def _registro_da_etapa(etapa, automacoes, situacao, mensagem, usuario_id, extras=None):
    """
    Monta o valor do campo da etapa. Sempre um dicionário novo: o SQLAlchemy não
    detecta alteração feita dentro do JSON já carregado.
    """

    if etapa["mesclar"]:
        anterior = automacoes.get(etapa["campo"]) or {}
        return {**anterior, "erro": mensagem} if situacao == "erro" else {**anterior, **(extras or {}), "erro": None}

    return {
        "situacao": situacao,
        "mensagem": mensagem,
        "executado_em": datetime.now().isoformat(timespec="seconds"),
        "usuario_id": usuario_id,
        **(extras or {}),
    }

def buscar_bloco(id_bloco):
    """Bloco da lista BLOCOS, ou None: só esses podem ser consultados e receber documentos."""

    try:
        id_bloco = int(id_bloco)
    except (TypeError, ValueError):
        return None

    return next((bloco for bloco in BLOCOS if bloco["id"] == id_bloco), None)

# =================================================================================================================================================================
# Montagem dos documentos do SEI (concessão e despacho)
# =================================================================================================================================================================

def preencher_modelo(arquivo, nome, valores):
    """
    Lê o modelo e troca cada @placeholder@ pelo valor, escapado para não quebrar o HTML.

    Args:
        arquivo (str): nome do arquivo na pasta de modelos em Z:.
        nome (str): o documento já com a contração, para as mensagens ("da concessão", "do despacho").
        valores (dict): valor de cada placeholder, pela chave sem as arrobas.

    Returns:
        str: HTML do modelo preenchido.
    """

    # Lê o modelo em Z:, com erro acionável quando a rede não responde.
    try:
        with open(f"{PASTA_MODELOS}\\{arquivo}", encoding="utf-8") as modelo:
            documento = modelo.read()

    except FileNotFoundError as erro:
        raise MontagemDocumentoFeriasError(
            f"Modelo {nome} não encontrado em Z:. Verifique o arquivo templates-sei\\{arquivo}."
        ) from erro

    except OSError as erro:
        raise MontagemDocumentoFeriasError(
            f"Não foi possível ler o modelo {nome} em Z:: {erro}"
        ) from erro

    for chave, valor in valores.items():
        # quote=False porque todo valor entra como texto do documento, nunca dentro de atributo.
        documento = documento.replace(f"@{chave}@", html.escape(str(valor), quote=False))

    restantes = sorted(set(PLACEHOLDER_RESTANTE.findall(documento)))

    if restantes:
        raise MontagemDocumentoFeriasError(
            f"O modelo {nome} tem campos que o Portal não preenche: {', '.join(restantes)}."
        )

    return documento

def _lei_do_tipo_de_cargo(tipo_grupo_cargo):
    """Escolhe a lei citada no documento a partir do tipo do grupo de cargo do servidor."""

    # Minúsculas e sem acento, para comparar com o texto livre que vem do RHNet.
    decomposto = unicodedata.normalize("NFD", str(tipo_grupo_cargo or "").strip())
    tipo = "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()

    for trecho, lei in LEIS_POR_TIPO_DE_CARGO:
        if trecho in tipo:
            return lei

    # Sem saber o tipo não dá para citar a lei, e citar a errada invalida a concessão.
    raise MontagemDocumentoFeriasError(
        f"Não foi possível identificar a lei aplicável: o grupo de cargo do servidor está como "
        f"\"{tipo_grupo_cargo or '—'}\". Corrija o cargo no RHNet e gere a concessão novamente."
    )

def _ordinal_da_parcela(parcela):
    """Texto da linha "Parcela" do documento: 1 vira "1ª parcela"."""

    numero = str(parcela or "").strip()

    if not numero.isdigit():
        raise MontagemDocumentoFeriasError(
            f"Parcela inválida no cadastro das férias: \"{parcela}\". Esperado o número da parcela."
        )

    return f"{int(numero)}ª parcela"

def montar_corpo_concessao_ferias(solicitacao):
    """
    Monta o corpo do documento de concessão de férias de uma parcela.

    Lê o modelo em Z:, escolhe a lei pelo tipo do grupo de cargo do servidor e preenche os dados da
    parcela. Qualquer inconsistência vira MontagemDocumentoFeriasError, que a esteira registra na
    tela sem avançar o status — assim nenhum documento incompleto entra no processo.

    Args:
        solicitacao (dict): a linha da esteira, como vem de listar_automacoes_service.

    Returns:
        str: HTML da seção "Corpo do Texto" do documento.
    """

    faltando = [
        rotulo for campo, rotulo in CAMPOS_OBRIGATORIOS
        if solicitacao.get(campo) is None or not str(solicitacao.get(campo)).strip()
    ]

    if faltando:
        raise MontagemDocumentoFeriasError(
            f"Dados faltando para montar a concessão: {', '.join(faltando)}."
        )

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

    return preencher_modelo(TEMPLATE_CONCESSAO_FERIAS, "da concessão", valores)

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

    nome, artigo = DOCUMENTOS[campo]["nome"], DOCUMENTOS[campo]["artigo"]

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
        _dados_do_sei(
            requisicao_incluir_documento_bloco(
                UNIDADE_SEI, bloco["id"], documento, f"{DOCUMENTOS[campo]['anotacao']}: {solicitacao.get('nome') or ''}"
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
    colhidas no bloco. Assinado, ele sai do bloco, para que o bloco permanente não acumule
    documentos antigos.
    """

    nome, artigo = DOCUMENTOS[campo]["nome"], DOCUMENTOS[campo]["artigo"]
    minimo = DOCUMENTOS[campo]["assinaturas_minimas"]

    registro = automacoes.get(campo) or {}
    documento = registro.get("documento")

    if not documento:
        raise RuntimeError(f"{nome.capitalize()} sem o número do documento: confira o processo no SEI.")

    dados = _dados_do_sei(
        requisicao_consultar_documento(UNIDADE_SEI, documento, sinRetornarAssinaturas="S"),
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

    # A assinatura é o que importa: se a retirada falhar, a esteira segue e a célula mostra o aviso.
    if registro.get("bloco"):
        try:
            _dados_do_sei(
                requisicao_retirar_documento_bloco(UNIDADE_SEI, registro["bloco"], documento),
                "retirada do bloco",
            )

        except Exception as e:
            logging.warning(f"{nome.capitalize()} {documento} assinad{artigo}, mas não saiu do bloco {registro['bloco']}: {e}")
            extras["aviso"] = f"Não saiu do bloco {registro['bloco']}: {e}"

    return f"Assinad{artigo}", extras

def _executar_concessao(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o documento de concessão das férias e o põe no bloco de assinatura, onde as
    unidades superiores colhem as assinaturas.
    """

    def incluir():
        # O texto é o modelo oficial mantido em Z:; a lei citada sai do tipo do grupo de cargo do servidor.
        return requisicao_incluir_documento_generico_sei(
            UNIDADE_SEI,
            solicitacao.get("processo"),
            ID_SERIE_CONCESSAO,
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
    """Lança as férias no RHNet."""

    # TODO: automação pendente. O caminho no RHNet (Ocorrências Servidor > Afastamento) está
    # esboçado em app/scripts/suspensao_de_ferias/bot_rhnet.py e precisa virar um bot próprio.
    raise NotImplementedError("Lançamento no RHNet ainda não automatizado.")

def _executar_despacho(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o despacho conclusivo, que cita a concessão assinada, e o põe no bloco de
    assinatura para a Gerente de Folha assinar.
    """

    def incluir():
        # O texto é o modelo oficial mantido em Z:, com o número da concessão no lugar do placeholder.
        documento_concessao = (automacoes.get("concessao") or {}).get("documento")

        if not str(documento_concessao or "").strip():
            raise MontagemDocumentoFeriasError("Concessão sem o número do documento: confira o processo no SEI.")

        corpo = preencher_modelo(TEMPLATE_DESPACHO_FERIAS, "do despacho", {"documento_concessao": documento_concessao})

        # O 4º argumento é a seção "Endereçamento-assunto" do despacho; o corpo vem do modelo em Z:.
        return requisicao_incluir_despacho(
            UNIDADE_SEI,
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
# Esteira das automações
# O mapa precisa vir depois das funções de execução, que ele referencia.
# =================================================================================================================================================================

# Um único mapa com a elegibilidade e as transições: incluir uma etapa nova é editar este dicionário.
# `campo` é a chave gravada no JSON e `mesclar` indica a etapa que complementa o registro de outra,
# como a verificação da assinatura, que entra dentro da concessão em vez de ter coluna própria.
# `exige_bloco` marca a etapa que só roda com um bloco de assinatura escolhido na tela.
# `botao` marca a etapa sem botão próprio, acionada pelo de outra: o status da linha decide qual das
# etapas daquele botão roda, como a verificação, que confere a concessão ou o despacho.
ETAPAS = {
    "concessao": {
        "exige": "aguardando_concessao",
        "proximo": "aguardando_assinatura_concessao",
        "campo": "concessao",
        "mesclar": False,
        "exige_bloco": True,
        "rotulo": "Gerar concessão",
        "verbo": "Gerar a concessão",
        "executar": _executar_concessao,
    },
    "verificar": {
        "exige": "aguardando_assinatura_concessao",
        "proximo": "aguardando_rhnet",
        "campo": "concessao",
        "mesclar": True,
        "exige_bloco": False,
        "rotulo": "Verificar assinatura",
        "verbo": "Verificar a assinatura",
        "executar": _executar_verificacao,
    },
    "rhnet": {
        "exige": "aguardando_rhnet",
        "proximo": "aguardando_informativo",
        "campo": "rhnet",
        "mesclar": False,
        "exige_bloco": False,
        "rotulo": "Incluir no RHNet",
        "verbo": "Incluir no RHNet",
        "executar": _executar_rhnet,
    },
    "despacho": {
        "exige": "aguardando_informativo",
        "proximo": "aguardando_assinatura_despacho",
        "campo": "despacho",
        "mesclar": False,
        "exige_bloco": True,
        "rotulo": "Gerar despacho",
        "verbo": "Gerar o despacho",
        "executar": _executar_despacho,
    },
    "verificar_despacho": {
        "exige": "aguardando_assinatura_despacho",
        "proximo": "concluido",
        "campo": "despacho",
        "mesclar": True,
        "exige_bloco": False,
        "botao": "verificar",
        "rotulo": "Verificar assinatura",
        "verbo": "Verificar a assinatura do despacho",
        "executar": _executar_verificacao_despacho,
    },
}

# =================================================================================================================================================================
# Services
# =================================================================================================================================================================

def etapas_do_botao(acao):
    """Etapas acionadas por um botão da tela: a dele mesmo e as que apontam para ele em `botao`."""

    return [etapa for chave, etapa in ETAPAS.items() if etapa.get("botao", chave) == acao]

def etapas_da_tela():
    """
    Um item por botão da tela, com o que o JavaScript usa: os status elegíveis de todas as etapas
    do botão, o texto do próprio botão e se ele pede bloco. A função de execução fica de fora, por
    não ser serializável.
    """

    return {
        acao: {
            "exige": [item["exige"] for item in etapas_do_botao(acao)],
            "rotulo": etapa["rotulo"],
            "verbo": etapa["verbo"],
            "exige_bloco": any(item["exige_bloco"] for item in etapas_do_botao(acao)),
        }
        for acao, etapa in ETAPAS.items()
        if "botao" not in etapa
    }

def automacao_inicial(usuario_id):
    """
    Esqueleto do JSON gravado em `automacoes` na primeira etapa executada, para a parcela que ainda não tem o
    campo. As etapas saem do próprio mapa ETAPAS, então uma etapa nova entra aqui sozinha.
    """

    return {
        "status": STATUS_INICIAL,
        "inicio": {
            "iniciada_em": datetime.now().isoformat(timespec="seconds"),
            "usuario_id": usuario_id,
        },
        **{etapa["campo"]: None for etapa in ETAPAS.values()},
    }

def executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes=None):
    """
    Executa uma etapa em uma solicitação e devolve o resultado para a tela.

    Relê o registro na API antes de agir e valida a elegibilidade aqui, sem
    confiar no que o navegador enviou. O resultado é "sucesso", "erro",
    "pendente" (a etapa ainda depende de algo de fora, como as assinaturas) ou
    "ignorado" (quando o registro está em outra etapa).

    `opcoes` leva o que a tela escolheu para a etapa, como o bloco de
    assinatura da concessão, já validado pela rota.
    """

    resposta = {"id": solicitacao_id, "resultado": "erro", "mensagem": "", "automacoes": None, "status": None}

    dados = listar_automacoes_service(ids=[solicitacao_id])

    if dados["status"] != "success":
        resposta["mensagem"] = dados.get("message") or "Não foi possível reler o registro."
        return resposta

    solicitacao = next((item for item in dados.get("solicitacoes") or [] if item.get("id") == solicitacao_id), None)

    if not solicitacao:
        return {**resposta, "resultado": "ignorado", "mensagem": "registro não está mais na esteira"}

    # Parcela ainda pendente entra na esteira agora: nasce com o esqueleto, na etapa inicial.
    automacoes = solicitacao.get("automacoes") or automacao_inicial(usuario_id)
    status_atual = status_da_automacao(automacoes)
    resposta.update({"automacoes": automacoes, "status": status_atual})

    # Um botão pode ter mais de uma etapa (a verificação da concessão e a do despacho): o status escolhe.
    etapa = next((item for item in etapas_do_botao(acao) if item["exige"] == status_atual), None)

    if not etapa:
        return {**resposta, "resultado": "ignorado", "mensagem": f"está em \"{ROTULOS.get(status_atual, status_atual)}\""}

    try:
        mensagem, extras = etapa["executar"](solicitacao, automacoes, usuario_id, opcoes or {})

    except NotImplementedError as e:
        # Integração pendente não é falha do registro: nada é gravado.
        return {**resposta, "mensagem": str(e)}

    except AssinaturaPendente as e:
        # Ainda faltam assinaturas: nada é gravado e a solicitação segue na mesma etapa.
        return {**resposta, "resultado": "pendente", "mensagem": str(e)}

    except Exception as e:
        logging.error(f"Erro na automação {acao} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")

        # Uma FalhaParcial traz o que já foi feito (a concessão gerada), para a nova tentativa não refazer.
        novas = {
            **automacoes,
            "status": status_atual,
            etapa["campo"]: _registro_da_etapa(etapa, automacoes, "erro", str(e), usuario_id, getattr(e, "extras", None)),
        }
        salvo = salvar_automacao_service(solicitacao_id, status_atual, novas, usuario_id)

        return {**resposta, "mensagem": str(e), "automacoes": novas if salvo["status"] == "success" else automacoes}

    novas = {
        **automacoes,
        "status": etapa["proximo"],
        etapa["campo"]: _registro_da_etapa(etapa, automacoes, "sucesso", mensagem, usuario_id, extras),
    }
    salvo = salvar_automacao_service(solicitacao_id, status_atual, novas, usuario_id)

    # A etapa rodou, mas o registro não pôde ser gravado: avisa em vez de dar sucesso.
    if salvo["status"] != "success":
        return {**resposta, "mensagem": f"{mensagem}, mas o resultado não foi salvo: {salvo.get('message') or ''}".strip()}

    return {**resposta, "resultado": "sucesso", "mensagem": mensagem, "automacoes": novas, "status": etapa["proximo"]}

# =================================================================================================================================================================
# Blocos de assinatura
# =================================================================================================================================================================

def consultar_bloco_service(id_bloco):
    """Consulta o bloco de assinatura no SEI e devolve o resumo exibido no modal, com os códigos do SEI já traduzidos."""

    try:
        dados = _dados_do_sei(requisicao_consultar_bloco(UNIDADE_SEI, id_bloco, "S"), "consulta do bloco")

        tipo = dados.get("Tipo") or ""
        estado = dados.get("Estado") or ""
        protocolos = dados.get("Protocolos") or []
        minimo = DOCUMENTOS[(buscar_bloco(dados.get("IdBloco")) or {}).get("documento", "concessao")]["assinaturas_minimas"]

        # Botão de disponibilidade do modal: aberto ou retornado disponibiliza, disponibilizado cancela.
        if estado in ESTADOS_QUE_RECEBEM:
            operacao = "disponibilizar"
        elif estado == "D":
            operacao = "cancelar_disponibilizacao"
        else:
            operacao = None

        return {
            "status": "success",
            "bloco": {
                "id": dados.get("IdBloco"),
                "descricao": dados.get("Descricao") or "",
                "tipo": TIPOS_BLOCO.get(tipo, tipo),
                "estado": estado,
                "estado_rotulo": ESTADOS_BLOCO.get(estado, estado),
                "recebe_documentos": estado in ESTADOS_QUE_RECEBEM,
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

    if operacao not in OPERACOES_BLOCO:
        return {"status": "error", "message": "Operação inválida."}

    detalhes = OPERACOES_BLOCO[operacao]

    try:
        _dados_do_sei(detalhes["requisicao"](UNIDADE_SEI, id_bloco), detalhes["acao"])

    except Exception as e:
        logging.error(f"Erro na {detalhes['acao']} {id_bloco}: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}

    # A operação já foi feita: se a releitura falhar, o modal só não se redesenha.
    return {"status": "success", "message": detalhes["feito"], "bloco": consultar_bloco_service(id_bloco).get("bloco")}
