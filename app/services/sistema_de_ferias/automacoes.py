# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import os
import traceback
from datetime import datetime

# Imports locais
from app.services.sistema_de_ferias.sistema_de_ferias import listar_automacoes_service, salvar_automacao_service
from app.utils.sei_API_utils import requisicao_incluir_despacho, requisicao_incluir_documento_generico_sei
from app.utils.sei_utils import assinar_documento, realizar_login_with_credentials, trocar_unidade, verificar_por_aviso
from app.utils.selenium_utils import iniciar_chrome

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

UNIDADE_SEI = "06630"                   # Código da SUFOP na API do SEI.
UNIDADE_SEI_NOME = "SEDUC/SUFOP-06630"  # Nome da unidade no SEI, usado na troca de unidade do navegador.

# TODO: confirmar o tipo de documento da concessão de férias no SEI (290 é o ofício usado na abertura do processo).
ID_SERIE_CONCESSAO = 290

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

# =================================================================================================================================================================
# Auxiliares
# =================================================================================================================================================================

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

# =================================================================================================================================================================
# Execução de cada etapa
# =================================================================================================================================================================

def _executar_concessao(solicitacao, automacoes, usuario_id):
    """Inclui no processo o documento de concessão das férias, pela API do SEI."""

    # TODO: texto provisório — conferir o modelo oficial da concessão de férias.
    corpo = f"""
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Concedo ao(à) servidor(a) <b>{html.escape(solicitacao.get('nome') or '')}</b>,
    CPF <b>{html.escape(solicitacao.get('cpf') or '')}</b>, vínculo <b>{html.escape(str(solicitacao.get('vinculo') or ''))}</b>,
    {solicitacao.get('dias') or ''} dia(s) de férias regulamentares referentes ao período aquisitivo de
    {solicitacao.get('inicio_aquisitivo') or ''} a {solicitacao.get('fim_aquisitivo') or ''}, para gozo no período de
    {solicitacao.get('inicio_gozo') or ''} a {solicitacao.get('fim_gozo') or ''}.</p>
    """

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

    # O link é o que a assinatura usa depois para abrir o documento no navegador.
    return "Gerado com sucesso", {"documento": dados.get("DocumentoFormatado"), "link": dados.get("LinkAcesso")}

def _executar_assinatura(solicitacao, automacoes, usuario_id):
    """Assina a concessão no SEI, por navegador, com a credencial de serviço da SUFOP."""

    link = (automacoes.get("concessao") or {}).get("link")
    if not link:
        raise RuntimeError("Concessão sem o link do documento. Gere a concessão novamente antes de assinar.")

    usuario = os.getenv("USUARIO_SEI_GERENTE_SUFOP")
    senha = os.getenv("SENHA_SEI_GERENTE_SUFOP")
    cargo = os.getenv("CARGO_SEI_GERENTE_SUFOP")

    # Sem credencial não vale abrir o navegador: o erro fica claro na tela.
    if not usuario or not senha or not cargo:
        raise RuntimeError(
            "Credenciais do SEI não configuradas: defina USUARIO_SEI_GERENTE_SUFOP, "
            "SENHA_SEI_GERENTE_SUFOP e CARGO_SEI_GERENTE_SUFOP no .env."
        )

    with iniciar_chrome() as driver:
        driver.maximize_window()
        realizar_login_with_credentials(driver, usuario, senha)
        verificar_por_aviso(driver)
        trocar_unidade(driver, UNIDADE_SEI_NOME)

        # Abre o próprio documento e assina na tela de visualização.
        driver.get(link)
        driver.switch_to.default_content()
        assinar_documento(driver, cargo, usuario, senha)

    return "Assinado com sucesso", {
        "assinada_em": datetime.now().isoformat(timespec="seconds"),
        "assinada_por": usuario_id,
    }

def _executar_rhnet(solicitacao, automacoes, usuario_id):
    """Lança as férias no RHNet."""

    # TODO: automação pendente. O caminho no RHNet (Ocorrências Servidor > Afastamento) está
    # esboçado em app/scripts/suspensao_de_ferias/bot_rhnet.py e precisa virar um bot próprio.
    raise NotImplementedError("Lançamento no RHNet ainda não automatizado.")

def _executar_despacho(solicitacao, automacoes, usuario_id):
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
# como a assinatura, que entra dentro da concessão em vez de ter coluna própria.
ETAPAS = {
    "concessao": {
        "exige": "aguardando_concessao",
        "proximo": "aguardando_assinatura_concessao",
        "campo": "concessao",
        "mesclar": False,
        "rotulo": "Gerar concessão",
        "verbo": "Gerar a concessão",
        "executar": _executar_concessao,
    },
    "assinar": {
        "exige": "aguardando_assinatura_concessao",
        "proximo": "aguardando_rhnet",
        "campo": "concessao",
        "mesclar": True,
        "rotulo": "Assinar",
        "verbo": "Assinar a concessão",
        "executar": _executar_assinatura,
    },
    "rhnet": {
        "exige": "aguardando_rhnet",
        "proximo": "aguardando_informativo",
        "campo": "rhnet",
        "mesclar": False,
        "rotulo": "Incluir no RHNet",
        "verbo": "Incluir no RHNet",
        "executar": _executar_rhnet,
    },
    "despacho": {
        "exige": "aguardando_informativo",
        "proximo": "concluido",
        "campo": "despacho",
        "mesclar": False,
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
    JSON pré-pronto gravado em `automacoes` quando as férias são confirmadas na página de consulta: é o que
    coloca a parcela na esteira. As etapas saem do próprio mapa ETAPAS, então uma etapa nova entra aqui sozinha.
    """

    return {
        "status": STATUS_INICIAL,
        "confirmacao": {
            "confirmado_em": datetime.now().isoformat(timespec="seconds"),
            "usuario_id": usuario_id,
        },
        **{etapa["campo"]: None for etapa in ETAPAS.values()},
    }

def executar_etapa_service(acao, solicitacao_id, usuario_id):
    """
    Executa uma etapa em uma solicitação e devolve o resultado para a tela.

    Relê o registro na API antes de agir e valida a elegibilidade aqui, sem
    confiar no que o navegador enviou. O resultado é "sucesso", "erro" ou
    "ignorado" (quando o registro está em outra etapa).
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

    automacoes = solicitacao.get("automacoes") or {}
    status_atual = status_da_automacao(automacoes)
    resposta.update({"automacoes": automacoes, "status": status_atual})

    if status_atual != etapa["exige"]:
        return {**resposta, "resultado": "ignorado", "mensagem": f"está em \"{ROTULOS.get(status_atual, status_atual)}\""}

    try:
        mensagem, extras = etapa["executar"](solicitacao, automacoes, usuario_id)

    except NotImplementedError as e:
        # Integração pendente não é falha do registro: nada é gravado.
        return {**resposta, "mensagem": str(e)}

    except Exception as e:
        logging.error(f"Erro na automação {acao} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")

        novas = {
            **automacoes,
            "status": status_atual,
            etapa["campo"]: _registro_da_etapa(etapa, automacoes, "erro", str(e), usuario_id),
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
