# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import Any, Dict, List, Optional
from urllib import response

# Imports de tercejsonify, iros
from flask import jsonify, session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException, NoSuchElementException

# Imports locais
from app.config.requests import requests_session
from app.routes.sistema_de_licenca_premio.mocks.preview_pdf_ficha_de_analise import mock
from app.routes.sistema_de_licenca_premio.mocks.preview_pdf_modulacao_gemos import mock as mock_modulacao_gemos
from app.services.sistema_de_licenca_premio.pdf_builder import (
    build_ficha_de_analise_pdf,
    build_modulacao_gemos_pdf,
)
from app.services.sistema_de_licenca_premio.utils import mascarar_cpf_sigla


################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def gerar_preview_pdf_local_bytes(tamanho: str) -> bytes:
    """Gera bytes do PDF de pré-visualização local (mock). "tamanho": p, m ou g."""
    tamanho = (tamanho or "m").strip().lower()
    preview_data = mock.get(tamanho, mock["m"])
    return build_ficha_de_analise_pdf(preview_data)


def gerar_preview_pdf_modulacao_gemos_bytes() -> bytes:
    """Gera bytes do PDF de teste da modulação GEMOS (mock da servidora de referência)."""
    return build_modulacao_gemos_pdf(mock_modulacao_gemos)


def listar_processos_atribuicao_service(
    filtro_atribuicao: Optional[str] = None,
    numero_processo: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Encaminha a chamada para a API SGDP (BFF) e retorna a lista completa de
    processos SEI da unidade SEDUC/SUPLIC-12479 para a página "Atribuir Processo".

    Args:
        filtro_atribuicao: "todos", "atribuidos" ou "sem_atribuicao".
        numero_processo: quando informado, repassa à API; filtro por
            igualdade exata com o número do processo (sem LIKE).

    Returns:
        Dict repassado da API SGDP: "status", "total", "rows" (lista
        completa). Cada linha inclui os campos usados pelo template e extras, com datas em
        "dd/mm/YYYY" ou textos como "Restrito".
    """
    payload: Dict[str, Any] = {
        "filtro_atribuicao": (filtro_atribuicao or "").strip(),
        "numero_processo": (numero_processo or "").strip(),
    }

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/listar_processos_atribuicao",
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    return response.json() or {}


def atribuir_processo_lp_portal_service(processo: str, analista_id: int | str) -> Dict[str, Any]:
    """
    Encaminha atribuição LP (SOAP SEI + ProcessoLP) para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/atribuir_processo",
        json={
            "processo": (processo or "").strip(),
            "analista_id": analista_id,
        },
        timeout=120,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault("message", f"Falha ao atribuir processo (HTTP {response.status_code}).")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def buscar_processos_atribuidos_a_mim_service() -> Dict[str, Any]:
    """
    Encaminha a chamada para a API SGDP (BFF) e retorna os processos LP
    atribuídos ao usuário logado (SGDP_SISTEMA_LP_PROCESSOS.analista_id).
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/processos_atribuidos_a_mim",
        json={},
        timeout=60,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao buscar processos atribuídos (HTTP {response.status_code}).",
        )
        return dados
    return dados or {"status": "success", "total": 0, "rows": []}


def get_link_processo_lp_service(processo: str) -> Dict[str, Any]:
    """
    Encaminha a consulta do LinkAcesso do processo SEI para a API SGDP (BFF LP).
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_link_processo",
        json={"processo": processo},
        timeout=30,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao obter link do processo (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def get_link_documento_lp_service(protocolo_documento: str) -> Dict[str, Any]:
    """
    Encaminha a consulta do LinkAcesso de um documento SEI para a API SGDP (BFF LP).
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_link_documento",
        json={"protocolo_documento": protocolo_documento},
        timeout=30,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao obter link do documento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def validar_evento_documento_lp_service(
    processo: str,
    evento: str,
    evento_referencia: str | None = None,
) -> Dict[str, Any]:
    """
    Encaminha validação de evento SEI no processo para a API SGDP (BFF LP).
    """
    payload = {"processo": processo, "evento": evento}
    if evento_referencia:
        payload["evento_referencia"] = evento_referencia

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/validar_evento_documento",
        json=payload,
        timeout=30,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao validar evento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def verificar_encaminhar_processo_lp_service(processo: str) -> Dict[str, Any]:
    """
    Encaminha verificação de assinatura do despacho SUPLIC para a API SGDP (BFF LP).
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/verificar_encaminhar_processo",
        json={"processo": processo},
        timeout=30,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao verificar encaminhamento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def salvar_dados_despacho_lp_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Encaminha a persistência dos dados do modal Gerar despacho para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/salvar_dados_despacho",
        json=payload or {},
        timeout=60,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault(
            "message",
            f"Falha ao salvar dados do despacho (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def sync_processos_sei_lp_service() -> Dict[str, Any]:
    """
    Encaminha sync read-only da unidade SUPLIC (LP) para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/sync_processos_sei",
        json={},
        timeout=300,
    )
    response.raise_for_status()
    return response.json() or {}


def buscar_dados_do_servidor_service(vinculo_id: int | str) -> Dict[str, Any]:
    """
    Encaminha a chamada para a API SGDP (BFF) e retorna os dados do servidor
    associados ao vinculo_id (nome, CPF, data de nascimento, lotação,
    habilitação, CRE e cargo atual).
    """
    if vinculo_id in (None, "", 0):
        raise ValueError("vinculo_id não informado")

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError) as error:
        raise ValueError("vinculo_id deve ser numérico") from error

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_dados_do_servidor",
        json={"vinculo_id": vinculo_id_int},
        timeout=60,
    )
    response.raise_for_status()
    resposta = response.json() or {}

    if resposta.get("status") != "success":
        raise RuntimeError(resposta.get("message") or "Falha ao buscar dados do servidor.")

    return resposta


def _vinculo_id_int(vinculo_id: int | str) -> int:
    if vinculo_id in (None, "", 0):
        raise ValueError("vinculo_id não informado")
    try:
        return int(vinculo_id)
    except (TypeError, ValueError) as error:
        raise ValueError("vinculo_id deve ser numérico") from error


def buscar_quinquenios_calculo_service(vinculo_id: int | str) -> Dict[str, Any]:
    """Encaminha a busca de quinquênios para a API SGDP."""
    vinculo_id_int = _vinculo_id_int(vinculo_id)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_quinquenios",
        json={"vinculo_id": vinculo_id_int},
        timeout=60,
    )
    response.raise_for_status()
    return response.json() or {}


def buscar_lp_usufruidas_calculo_service(vinculo_id: int | str) -> Dict[str, Any]:
    """Encaminha a busca de LP usufruídas para a API SGDP."""
    vinculo_id_int = _vinculo_id_int(vinculo_id)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
        json={"vinculos_id": [vinculo_id_int]},
        timeout=60,
    )
    try:
        dados = response.json()
    except ValueError:
        dados = None

    if response.status_code >= 400:
        if isinstance(dados, dict):
            dados.setdefault("status", "error")
            dados.setdefault("message", "Erro ao buscar LP usufruídas.")
            return dados
        return {
            "status": "error",
            "message": f"Erro ao buscar LP usufruídas (HTTP {response.status_code}).",
        }

    # A API pode devolver lista pura ou envelope com status
    if isinstance(dados, list):
        return {"status": "success", "data": dados}
    return dados or {"status": "success", "data": []}


def buscar_afastamentos_lp_calculo_service(vinculo_id: int | str) -> Dict[str, Any]:
    """Encaminha a busca de afastamentos LP (novo) para a API SGDP, sem filtro de datas."""
    vinculo_id_int = _vinculo_id_int(vinculo_id)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo",
        json={"vinculo_id": vinculo_id_int},
        timeout=60,
    )
    response.raise_for_status()
    return response.json() or {}


def incluir_afastamento_lp_manual_calculo_service(
    vinculo_id: int | str,
    data_de_inicio: str,
    data_de_termino: str,
) -> Dict[str, Any]:
    """
    Encaminha a inclusão manual de Licença-Prêmio para a API SGDP.

    Returns:
        Dict com status da API. Em erro de validação, inclui a chave
        ``http_status`` com o código HTTP retornado pela API.
    """
    vinculo_id_int = _vinculo_id_int(vinculo_id)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_afastamento_lp_manual",
        json={
            "vinculo_id": vinculo_id_int,
            "data_de_inicio": data_de_inicio,
            "data_de_termino": data_de_termino,
        },
        timeout=60,
    )
    dados = response.json() if response.content else {}
    if response.status_code >= 400:
        if not isinstance(dados, dict):
            dados = {"status": "error", "message": "Falha ao incluir registro."}
        dados.setdefault("status", "error")
        dados.setdefault("message", "Falha ao incluir registro.")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}

def gerar_ficha_de_analise_pdf_bytes(form_data: Dict[str, Any], vinculo_id: int | str) -> bytes:
    """
    Gera os bytes do PDF da ficha de análise consultando os afastamentos via API.
    
    """
    resposta_servidor = buscar_dados_do_servidor_service(vinculo_id)
    servidor_data = resposta_servidor.get("data")
    if not servidor_data:
        raise RuntimeError("Falha ao compor a ficha: dados do servidor não encontrados para o vínculo informado.")

    campos_obrigatorios = [
        "nome",
        "data_nascimento",
        "cpf",
        "lotacao",
        "habilitacao",
        "cre",
        "cargo_atual",
    ]
    campos_faltantes = [campo for campo in campos_obrigatorios if not servidor_data.get(campo)]
    if campos_faltantes:
        raise RuntimeError(
            "Falha ao compor a ficha: dados obrigatórios do servidor ausentes: "
            + ", ".join(campos_faltantes)
        )

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo",
        json={"vinculo_id": int(vinculo_id)},
        timeout=60,
    )
    response.raise_for_status()
    resposta = response.json() or {}
    if resposta.get("status") != "success":
        raise RuntimeError(resposta.get("message") or "Falha ao buscar afastamentos.")

    afastamentos = resposta.get("data") or []

    response_averb = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_averbacoes",
        json={"vinculo_id": int(vinculo_id)},
        timeout=60,
    )
    response_averb.raise_for_status()
    resposta_averb = response_averb.json() or {}
    if resposta_averb.get("status") != "success":
        raise RuntimeError(resposta_averb.get("message") or "Falha ao buscar averbações.")

    averbacoes = resposta_averb.get("data") or []

    dados: Dict[str, Any] = {
        "data_referencia": datetime.now().strftime("%d/%m/%Y"),
        "numero_processo": form_data.get("numero_processo"),
        "vinculo": form_data.get("vinculo"),
        "nome": servidor_data["nome"],
        "data_nascimento": servidor_data["data_nascimento"],
        "cpf": servidor_data["cpf"],
        "lotacao": servidor_data["lotacao"],
        "habilitacao": servidor_data["habilitacao"],
        "cre": servidor_data["cre"],
        "cargo_atual": servidor_data["cargo_atual"],
        "data_inicio_vinculo": servidor_data.get("data_inicio_vinculo"),
        "motivacao": form_data.get("motivacao"),
        "processo_aposentadoria": form_data.get("processo_aposentadoria"),
        "contrata": form_data.get("contrata"),
        "exonera": form_data.get("exonera"),
        "rescinde": form_data.get("rescinde"),
        "enquadra": form_data.get("enquadra"),
        "opcao": form_data.get("opcao"),
        "cancela_opcao": form_data.get("cancela_opcao"),
        "afastamento_gera_contrato": bool(form_data.get("gera_contrato")),
        "afastamentos": afastamentos,
        "averbacoes": averbacoes,
        "quinquenios": [],
    }

    return build_ficha_de_analise_pdf(dados)

# Cadastrar LP Services
def buscar_dados_ranking_service(payload):
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_dados_ranking",
        json=payload
    )
    return response.json() or {}

# def get_ocorrencias_vinculo_service(data):
#     return requests_session.post(
#         f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_vinculo",
#         json=data
#     )

# Gerar Deferimento Services
def verificar_servidor_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/verificar_servidor_gevan",
        json=data
    )

def cadastrar_ocorrencia_manual_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_ocorrencia_gevan_manual",
        json=data
    )

def excluir_ocorrencia_manual_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/excluir_ocorrencia_gevan_manual",
        json=data
    )

def enviar_servidor_gefop_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/enviar_servidor_gefop",
        json=data
    )

def get_ocorrencias_manuais_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_manuais_vinculo",
        json=data
    )

def buscar_pdf_service(id_afastamento):
    # Busca apenas o JSON com o caminho na API
    return requests_session.get(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_caminho_pdf/{id_afastamento}"
    )

def concluir_gefop_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/concluir_gefop",
        json=data
    )

def gerenciar_lock(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/gerenciar_lock",
        json=data
    )

def get_ocorrencias_validadas_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_validadas_vinculo",
        json=data
    )

def validar_ocorrencia_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/validar_ocorrencia_vinculo",
        json=data
    )

def marcar_sem_ocorrencias_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/marcar_sem_ocorrencias", # Removido o _service do final
        json=data
    )

################################################################################################################################################################################################
# Helpers
################################################################################################################################################################################################

