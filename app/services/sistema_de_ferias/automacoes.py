# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import traceback
from datetime import datetime

# Imports locais
from app.services.sistema_de_ferias.concessao import montar_corpo_concessao_ferias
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
    "concluido": "concluído",
}

# Blocos de assinatura oferecidos no select da tela. O SEI não tem operação que liste os blocos de
# uma unidade, então a lista fica aqui: um bloco novo é uma linha a mais.
BLOCOS = [
    {"id": 1927078, "descricao": "Concessão de férias"},
]

# Assinaturas que a concessão precisa ter no SEI para a esteira seguir para o RHNet.
ASSINATURAS_MINIMAS = 2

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
    """A concessão ainda não tem as assinaturas mínimas. Não é falha: nada é gravado."""

class FalhaParcial(RuntimeError):
    """
    Falha de uma etapa que já produziu dados a guardar, como a concessão que entrou no processo mas
    não no bloco. `extras` vai para o registro de erro, e a nova tentativa parte deles.
    """

    def __init__(self, mensagem, extras):
        super().__init__(mensagem)
        self.extras = extras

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
    """Bloco da lista BLOCOS, ou None: só esses podem ser consultados e receber concessões."""

    try:
        id_bloco = int(id_bloco)
    except (TypeError, ValueError):
        return None

    return next((bloco for bloco in BLOCOS if bloco["id"] == id_bloco), None)

# =================================================================================================================================================================
# Execução de cada etapa
# =================================================================================================================================================================

def _executar_concessao(solicitacao, automacoes, usuario_id, opcoes):
    """
    Inclui no processo o documento de concessão das férias, pela API do SEI, e o põe no bloco de
    assinatura escolhido na tela, onde as unidades superiores colhem as assinaturas.
    """

    bloco = opcoes.get("bloco")
    if not bloco:
        raise RuntimeError("Selecione o bloco de assinatura antes de gerar a concessão.")

    # Nova tentativa de quem já tem a concessão no processo mas não entrou no bloco: reaproveita o
    # documento em vez de gerar um segundo.
    anterior = automacoes.get("concessao") or {}
    documento, link = anterior.get("documento"), anterior.get("link")

    if not documento:
        # O texto é o modelo oficial mantido em Z:; a lei citada sai do tipo do grupo de cargo do servidor.
        corpo = montar_corpo_concessao_ferias(solicitacao)

        dados = _dados_do_sei(
            requisicao_incluir_documento_generico_sei(
                UNIDADE_SEI,
                solicitacao.get("processo"),
                ID_SERIE_CONCESSAO,
                ConteudoSecoes=[
                    {"Nome": "Corpo do Texto", "Conteudo": corpo},
                    {"Nome": "Data do documento", "Conteudo": ""},
                    {"Nome": "Rodapé", "Conteudo": ""},
                ],
            ),
            "inclusão da concessão",
        )
        documento, link = dados.get("DocumentoFormatado"), dados.get("LinkAcesso")

    gerado = {"documento": documento, "link": link}

    try:
        _dados_do_sei(
            requisicao_incluir_documento_bloco(
                UNIDADE_SEI, bloco["id"], documento, f"Concessão de férias: {solicitacao.get('nome') or ''}"
            ),
            "inclusão no bloco",
        )

    except Exception as e:
        raise FalhaParcial(f"Concessão {documento} gerada, mas não entrou no bloco {bloco['id']}: {e}", gerado) from e

    return f"Gerada e incluída no bloco {bloco['id']}", {
        **gerado,
        "bloco": bloco["id"],
        "incluida_no_bloco_em": datetime.now().isoformat(timespec="seconds"),
    }

def _executar_verificacao(solicitacao, automacoes, usuario_id, opcoes):
    """
    Confere no SEI se a concessão já tem as assinaturas mínimas, colhidas pelas unidades superiores no
    bloco. Assinada, ela sai do bloco, para que o bloco permanente não acumule concessões antigas.
    """

    concessao = automacoes.get("concessao") or {}
    documento = concessao.get("documento")

    if not documento:
        raise RuntimeError("Concessão sem o número do documento: confira o processo no SEI.")

    dados = _dados_do_sei(
        requisicao_consultar_documento(UNIDADE_SEI, documento, sinRetornarAssinaturas="S"),
        "consulta da concessão",
    )
    assinaturas = dados.get("Assinaturas") or []

    if len(assinaturas) < ASSINATURAS_MINIMAS:
        raise AssinaturaPendente(f"{len(assinaturas)} de {ASSINATURAS_MINIMAS} assinaturas")

    extras = {
        "assinada_em": datetime.now().isoformat(timespec="seconds"),
        "assinaturas": [assinatura.get("Nome") for assinatura in assinaturas],
        "verificada_por": usuario_id,
    }

    # A assinatura é o que importa: se a retirada falhar, a esteira segue e a célula mostra o aviso.
    if concessao.get("bloco"):
        try:
            _dados_do_sei(
                requisicao_retirar_documento_bloco(UNIDADE_SEI, concessao["bloco"], documento),
                "retirada do bloco",
            )

        except Exception as e:
            logging.warning(f"Concessão {documento} assinada, mas não saiu do bloco {concessao['bloco']}: {e}")
            extras["aviso"] = f"Não saiu do bloco {concessao['bloco']}: {e}"

    return "Assinada", extras

def _executar_rhnet(solicitacao, automacoes, usuario_id, opcoes):
    """Lança as férias no RHNet."""

    # TODO: automação pendente. O caminho no RHNet (Ocorrências Servidor > Afastamento) está
    # esboçado em app/scripts/suspensao_de_ferias/bot_rhnet.py e precisa virar um bot próprio.
    raise NotImplementedError("Lançamento no RHNet ainda não automatizado.")

def _executar_despacho(solicitacao, automacoes, usuario_id, opcoes):
    """Inclui no processo o despacho informativo, pela API do SEI."""

    assunto = '<p class="Texto_Alinhado_Esquerda"><b>Assunto: Férias regulamentares - informativo.</b></p>'

    # TODO: texto provisório — conferir o modelo oficial do despacho informativo.
    corpo = f"""
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Informamos que as férias do(a) servidor(a)
    <b>{html.escape(solicitacao.get('nome') or '')}</b>, referentes ao período de
    {solicitacao.get('inicio_gozo') or ''} a {solicitacao.get('fim_gozo') or ''}, foram concedidas e lançadas
    no sistema de recursos humanos.</p>
    """

    dados = _dados_do_sei(
        requisicao_incluir_despacho(UNIDADE_SEI, solicitacao.get("processo"), solicitacao.get("nome"), assunto, corpo, ""),
        "inclusão do despacho",
    )

    return "Gerado com sucesso", {"documento": dados.get("DocumentoFormatado"), "link": dados.get("LinkAcesso")}

# =================================================================================================================================================================
# Esteira das automações
# O mapa precisa vir depois das funções de execução, que ele referencia.
# =================================================================================================================================================================

# Um único mapa com a elegibilidade e as transições: incluir uma etapa nova é editar este dicionário.
# `campo` é a chave gravada no JSON e `mesclar` indica a etapa que complementa o registro de outra,
# como a verificação da assinatura, que entra dentro da concessão em vez de ter coluna própria.
# `exige_bloco` marca a etapa que só roda com um bloco de assinatura escolhido na tela.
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
        "verbo": "Verificar a assinatura da concessão",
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
        "proximo": "concluido",
        "campo": "despacho",
        "mesclar": False,
        "exige_bloco": False,
        "rotulo": "Gerar despacho",
        "verbo": "Gerar o despacho",
        "executar": _executar_despacho,
    },
}

# =================================================================================================================================================================
# Services
# =================================================================================================================================================================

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

    etapa = ETAPAS[acao]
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

    if status_atual != etapa["exige"]:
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

def _resumo_do_bloco(dados):
    """Resumo que o modal do bloco exibe, com os códigos do SEI já traduzidos."""

    tipo = dados.get("Tipo") or ""
    estado = dados.get("Estado") or ""
    protocolos = dados.get("Protocolos") or []

    # Botão de disponibilidade do modal: aberto ou retornado disponibiliza, disponibilizado cancela.
    if estado in ESTADOS_QUE_RECEBEM:
        operacao = "disponibilizar"
    elif estado == "D":
        operacao = "cancelar_disponibilizacao"
    else:
        operacao = None

    return {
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
        "assinados": sum(1 for protocolo in protocolos if len(protocolo.get("Assinaturas") or []) >= ASSINATURAS_MINIMAS),
    }

def consultar_bloco_service(id_bloco):
    """Consulta o bloco de assinatura no SEI e devolve o resumo exibido no modal."""

    try:
        dados = _dados_do_sei(requisicao_consultar_bloco(UNIDADE_SEI, id_bloco, "S"), "consulta do bloco")
        return {"status": "success", "bloco": _resumo_do_bloco(dados)}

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
