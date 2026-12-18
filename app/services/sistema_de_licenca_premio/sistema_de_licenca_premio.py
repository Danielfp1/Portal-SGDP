# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import shutil
import json
import time
import traceback
import re
from typing import Any, Dict, List, Optional
from urllib import response
from pathlib import Path
from dateutil.relativedelta import relativedelta

# Imports de tercejsonify, iros
from flask import jsonify, session
from requests import RequestException
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException, NoSuchElementException

# Imports locais
from app.config.requests import requests_session
from ...utils.sei_API_utils import docs_assinados_bloco01_encaminhar_bloco02, requisicao_incluir_documento_bloco, requisicao_retirar_documento_bloco, requisicao_consultar_processo, requisicao_consultar_documento, requisicao_disponibilizar_bloco, requisicao_consultar_bloco
from ...forms.sistema_de_licenca_premio.analise_sgdp.blocos_assinaturas import BLOCOS_ASSINATURAS, BLOCOS_ORIGEM
from app.routes.sistema_de_licenca_premio.mocks.preview_pdf_ficha_de_analise import mock
from app.services.sistema_de_licenca_premio.cargo_ficha import (
    formatar_cargo_ficha,
    remover_paragrafo_funcao,
)
from app.services.sistema_de_licenca_premio.calculo_vinculo_lp import (
    filtrar_ocorrencias_do_calculo,
    fim_inclusivo_tempo_servico,
    selecionar_averbacoes,
)
from app.services.sistema_de_licenca_premio.pdf_builder import (
    _parse_data as _parse_data_pdf,
    build_ficha_de_analise_pdf,
    build_relatorio_de_modulacao_pdf,
    calcular_afastamento_soma_formatada,
    calcular_averbacao_formatada,
    calcular_tempo_total_formatado,
)
from app.services.sistema_de_licenca_premio.utils import (
    mascarar_cpf_sigla,
    rotulo_data_publicacao_aposentadoria,
)
from app.utils.sei_API_utils import requisicao_consultar_documento, requisicao_consultar_processo, requisicao_enviar_processo, requisicao_incluir_anexo, requisicao_incluir_despacho, requisicao_reabrir_processo, requisicao_retirar_documento_bloco, requisicao_incluir_documento_bloco
from ...forms.sistema_de_licenca_premio.analise_sgdp.blocos_assinaturas import BLOCOS_ORIGEM, BLOCOS_ASSINATURAS

################################################################################################################################################################################################
# Globais
################################################################################################################################################################################################
UNIDADE_SUPLIC = 12479
UNIDADE_GABINETE = 405
UNIDADE_GEVAN = 11158
UNIDADE_GEFOP = 11159

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def gerar_preview_pdf_local_bytes(tamanho: str) -> bytes:
    """Gera bytes do PDF de pré-visualização local (mock). "tamanho": p, m ou g."""
    tamanho = (tamanho or "m").strip().lower()
    preview_data = mock.get(tamanho, mock["m"])
    return build_ficha_de_analise_pdf(preview_data)


def _texto_filtro_listagem_lp(valor: Any) -> str:
    """Texto do filtro de listagem. Número vindo do JSON também vira string."""
    if valor is None:
        return ""
    return str(valor).strip()


def listar_processos_atribuicao_service(
    filtro_atribuicao: Optional[str] = None,
    numero_processo: Optional[str] = None,
    filtro_status: Optional[str] = None,
    filtro_cre: Any = None,
    filtro_unidade: Any = None,
) -> Dict[str, Any]:
    """
    Encaminha a chamada para a API SGDP (BFF) e retorna a lista completa de
    processos SEI da unidade SEDUC/SUPLIC-12479 para a página "Atribuir Processo".

    Args:
        filtro_atribuicao: "todos", "atribuidos" ou "sem_atribuicao".
        numero_processo: quando informado, repassa à API; um trecho
            dos dígitos basta, sem exigir o número inteiro.
        filtro_status: "todos", "sem_status" ou id de ProcessoLpStatus.
        filtro_cre: "todos" ou id de coordenação regional.
        filtro_unidade: "todos" ou id de unidade.

    Returns:
        Dict repassado da API SGDP: "status", "total", "status_opcoes",
        "rows" (lista completa). Cada linha inclui os campos usados pelo
        template e extras, com datas em "dd/mm/YYYY" ou textos como "Restrito".
    """
    payload: Dict[str, Any] = {
        "filtro_atribuicao": _texto_filtro_listagem_lp(filtro_atribuicao),
        "numero_processo": _texto_filtro_listagem_lp(numero_processo),
        "filtro_status": _texto_filtro_listagem_lp(filtro_status),
        "filtro_cre": _texto_filtro_listagem_lp(filtro_cre),
        "filtro_unidade": _texto_filtro_listagem_lp(filtro_unidade),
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


def marcar_nao_lp_portal_service(processo: str) -> Dict[str, Any]:
    """Encaminha a marca de processo que não é LP (status 0) para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/marcar_nao_lp",
        json={"processo": (processo or "").strip()},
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
            f"Falha ao marcar processo como não é LP (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def consulta_processo_lp_service(
    filtro_atribuicao: Optional[str] = None,
    numero_processo: Optional[str] = None,
    filtro_status: Optional[str] = None,
    filtro_cre: Any = None,
    filtro_unidade: Any = None,
    termo_servidor: Optional[str] = None,
    busca: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Encaminha a listagem da Consulta de Processo (linha vigente de ProcessoLP).
    """
    payload: Dict[str, Any] = {
        "filtro_atribuicao": _texto_filtro_listagem_lp(filtro_atribuicao),
        "numero_processo": _texto_filtro_listagem_lp(numero_processo),
        "filtro_status": _texto_filtro_listagem_lp(filtro_status),
        "filtro_cre": _texto_filtro_listagem_lp(filtro_cre),
        "filtro_unidade": _texto_filtro_listagem_lp(filtro_unidade),
        "termo_servidor": _texto_filtro_listagem_lp(termo_servidor),
        "busca": _texto_filtro_listagem_lp(busca),
    }

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/consulta_processo",
        json=payload,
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
        dados.setdefault("message", f"Falha ao consultar processos (HTTP {response.status_code}).")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def preencher_vazios_consulta_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a gravação do Editar. Despachos pode atribuir no SEI antes de gravar."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/consulta_processo/preencher_vazios",
        json=payload or {},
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
        dados.setdefault(
            "message",
            f"Falha ao gravar os dados do processo (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def _post_api_lp(
    caminho: str,
    payload: Dict[str, Any],
    mensagem_falha: str,
    timeout: int = 60,
) -> Dict[str, Any]:
    """POST no BFF da API de Licença Prêmio. Devolve o JSON e, em falha, http_status."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/{caminho}",
        json=payload or {},
        timeout=timeout,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault("message", f"{mensagem_falha} (HTTP {response.status_code}).")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def listar_despachos_concessorios_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a listagem da fila de despachos concessórios."""
    return _post_api_lp(
        "despachos_concessorios/listar",
        payload,
        "Falha ao listar despachos concessórios",
    )


def preparar_despacho_concessorio_lp_bff_service(
    processo: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """Encaminha o estado do modal. Não grava."""
    corpo: Dict[str, Any] = {"processo": (processo or "").strip()}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    return _post_api_lp(
        "despachos_concessorios/preparar",
        corpo,
        "Falha ao preparar o despacho concessório",
    )


def gravar_numeros_despacho_concessorio_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a gravação dos números do passo 1. Não inclui no SEI."""
    return _post_api_lp(
        "despachos_concessorios/visualizar",
        payload,
        "Falha ao gravar os números do despacho",
    )


def conferir_despacho_concessorio_lp_bff_service(
    processo: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """Encaminha o visto Certo."""
    corpo: Dict[str, Any] = {"processo": (processo or "").strip()}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    return _post_api_lp(
        "despachos_concessorios/conferir",
        corpo,
        "Falha ao marcar o despacho como certo",
    )


def listar_blocos_assinatura_despacho_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a consulta dos blocos do cargo. Não chama sei_api."""
    return _post_api_lp(
        "blocos_assinatura_despacho",
        payload,
        "Falha ao consultar os blocos",
        timeout=90,
    )


def incluir_despacho_concessorio_bloco_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a inclusão do despacho já gravado no bloco. Não chama sei_api."""
    return _post_api_lp(
        "incluir_despacho_concessorio_bloco",
        payload,
        "Falha ao incluir o despacho no bloco",
        timeout=130,
    )


def enviar_despacho_concessorio_sei_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Inclui o despacho concessório no SEI. O timeout cobre a chamada ao SEI."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/despachos_concessorios/enviar_sei",
        json=payload or {},
        timeout=130,
    )
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault("message", "Falha ao enviar o despacho ao SEI.")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def editar_observacao_consulta_lp_bff_service(
    processo: str,
    processo_lp_id: Any = None,
    observacao: Any = None,
) -> Dict[str, Any]:
    """Encaminha a nota interna da Consulta. Não mexe na motivação."""
    corpo: Dict[str, Any] = {
        "processo": (processo or "").strip(),
        "observacao": observacao if observacao is not None else "",
    }
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/consulta_processo/editar_observacao",
        json=corpo,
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
            f"Falha ao gravar a observação (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def marcar_nao_lp_consulta_lp_bff_service(
    processo: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """Encaminha a marca Não é LP da Consulta para a linha clicada."""
    corpo: Dict[str, Any] = {"processo": (processo or "").strip()}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/consulta_processo/marcar_nao_lp",
        json=corpo,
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
            f"Falha ao marcar processo como não é LP (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def historico_processo_lp_service(
    processo: Optional[str] = None,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """
    Encaminha a leitura do histórico da linha ativa escolhida.
    """
    corpo: Dict[str, Any] = {"processo": (processo or "").strip()}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/historico_processo_lp",
        json=corpo,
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
            f"Falha ao consultar o histórico (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def buscar_processos_atribuidos_a_mim_service(analista_id: Any = None) -> Dict[str, Any]:
    """
    Encaminha a listagem para a API SGDP.

    Sem analista_id, a fila é a de quem está logado. O id de outra pessoa
    só vale para Atribuidor SUPLIC (3) e Desenvolvedor (11).
    """
    corpo: Dict[str, Any] = {}
    if analista_id is not None and str(analista_id).strip() != "":
        corpo["analista_id"] = analista_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/processos_atribuidos_a_mim",
        json=corpo,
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
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success", "total": 0, "rows": []}


def listar_analise_final_service(
    filtro_atribuicao: Any = None,
    numero_processo: Any = None,
    filtro_cre: Any = None,
    filtro_unidade: Any = None,
    termo_servidor: Any = None,
    busca: Any = None,
) -> Dict[str, Any]:
    """Fila do status 6 (Análise Final), sem filtro de analista."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/analise_final/listar",
        json={
            "filtro_atribuicao": filtro_atribuicao,
            "numero_processo": numero_processo,
            "filtro_cre": filtro_cre,
            "filtro_unidade": filtro_unidade,
            "termo_servidor": termo_servidor,
            "busca": busca,
        },
        timeout=60,
    )
    dados = _corpo_api_lp(response)
    if dados.get("status") == "success":
        dados.setdefault("total", 0)
        dados.setdefault("rows", [])
        dados.setdefault("cre_opcoes", [])
        dados.setdefault("unidade_opcoes", [])
        dados.setdefault("atribuicao_opcoes", [
            {"id": "todos", "total": 0},
            {"id": "atribuidos", "total": 0},
            {"id": "sem_atribuicao", "total": 0},
        ])
        dados.setdefault("total_cre", 0)
        dados.setdefault("total_unidade", 0)
    return dados


def decidir_analise_final_service(
    processo: str,
    decisao: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """Registra parecer favorável ou desfavorável. Não chama o SEI."""
    corpo: Dict[str, Any] = {"processo": processo, "decisao": decisao}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/analise_final/decidir",
        json=corpo,
        timeout=60,
    )
    return _corpo_api_lp(response)


def montar_form_ficha_gravada(dados_ficha: Dict[str, Any]) -> Dict[str, Any]:
    """
    Monta o formulário do PDF só com campos já gravados na ficha.

    Não inclui nome do usuário logado: o PDF é só leitura.
    """
    dados = dados_ficha or {}
    mov = dados.get("movimentacoes_json")
    if not isinstance(mov, dict):
        mov = {}
    qtd = dados.get("qtd_meses_concedido")
    if qtd in (None, ""):
        qtd_gravada = ""
    else:
        try:
            qtd_int = int(qtd)
        except (TypeError, ValueError):
            qtd_gravada = ""
        else:
            qtd_gravada = qtd_int if qtd_int >= 0 else ""
    return {
        "numero_processo": dados.get("numero_processo") or "",
        "processo": dados.get("numero_processo") or "",
        "numero_evento": dados.get("numero_evento") or "",
        "vinculo": dados.get("vinculo") or "",
        "habilitacao": dados.get("habilitacao") or "",
        "idade": dados.get("idade") or "",
        "tipo": dados.get("tipo_processo") or "",
        "data_inicial_licenca": dados.get("data_inicial_gozo") or "",
        "qtd_meses_concedido": qtd_gravada,
        "motivacao": dados.get("motivacao") or "",
        "processo_aposentadoria": dados.get("processo_aposentadoria") or "",
        "gera_contrato": bool(dados.get("gera_contrato")),
        "mov_nomeia": mov.get("nomeia") or "",
        "contrata": mov.get("contrata") or "",
        "exonera": mov.get("exonera") or "",
        "rescinde": mov.get("rescinde") or "",
        "enquadra": mov.get("enquadra") or "",
        "opcao": mov.get("opcao") or "",
        "cancela_opcao": mov.get("cancela_opcao") or "",
        "analista_nome": "",
        "analista_cargo": "",
    }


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


def get_link_documento_lp_service(
    protocolo_documento: str,
    processo: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Encaminha a consulta do LinkAcesso de um documento SEI para a API SGDP (BFF LP).
    """
    payload: Dict[str, Any] = {"protocolo_documento": protocolo_documento}
    if processo:
        payload["processo"] = processo
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_link_documento",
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
            f"Falha ao obter link do documento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def validar_evento_documento_lp_service(
    processo: str,
    evento: str,
    exigir_mesmo_processo: bool = True,
) -> Dict[str, Any]:
    """
    Encaminha validação de evento SEI no processo para a API SGDP (BFF LP).
    """
    payload = {
        "processo": processo,
        "evento": evento,
        "exigir_mesmo_processo": exigir_mesmo_processo,
    }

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


def listar_documentos_processo_lp_service(processo: str) -> Dict[str, Any]:
    """
    Encaminha a listagem de documentos do processo no SEI para a API SGDP (BFF LP).
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/listar_documentos_processo",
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
            f"Falha ao listar documentos (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def detalhar_documentos_processo_lp_service(
    processo: str,
    documentos: list,
) -> Dict[str, Any]:
    """
    Encaminha o detalhamento de um lote de documentos do processo no SEI para a API SGDP (BFF LP).
    """
    payload: Dict[str, Any] = {"processo": processo, "documentos": documentos}
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/detalhar_documentos_processo",
        json=payload,
        timeout=45,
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
            f"Falha ao detalhar documentos (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def limpar_evento_despacho_etapa_lp_service(processo: str) -> Dict[str, Any]:
    """
    Encaminha limpeza da chave de despacho da etapa (documento órfão) para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/limpar_evento_despacho_etapa",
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
            f"Falha ao limpar registro do documento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def substituir_evento_despacho_etapa_lp_service(
    processo: str,
    protocolo_documento: str,
) -> Dict[str, Any]:
    """
    Encaminha religação da chave de despacho a um documento existente para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/substituir_evento_despacho_etapa",
        json={
            "processo": processo,
            "protocolo_documento": protocolo_documento,
        },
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
            f"Falha ao vincular o documento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def verificar_encaminhar_processo_lp_service(
    processo: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """
    Encaminha verificação de assinatura do despacho SUPLIC para a API SGDP (BFF LP).
    """
    corpo: Dict[str, Any] = {"processo": processo}
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/verificar_encaminhar_processo",
        json=corpo,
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


def recomendar_template_despacho_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a recomendação de modelo de despacho SUPLIC para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/recomendar_template_despacho",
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
            f"Falha ao recomendar o modelo do despacho (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def tokens_teor_despacho_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a leitura dos tokens de prosa do despacho SUPLIC para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/tokens_teor_despacho",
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
            f"Falha ao buscar os tokens do despacho (HTTP {response.status_code}).",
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


def associar_vinculo_processo_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha a associação de vínculo ao processo para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/associar_vinculo",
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
            f"Falha ao associar o vínculo (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def enviar_ficha_de_analise_lp_bff_service(
    processo: str,
    vinculo_id: int,
    conteudo_pdf: str,
    processo_lp_id: Any = None,
    substituir: bool = False,
) -> Dict[str, Any]:
    """Encaminha o PDF da ficha de análise para inclusão no SEI via API SGDP."""
    corpo: Dict[str, Any] = {
        "processo": processo,
        "vinculo_id": vinculo_id,
        "conteudo_pdf": conteudo_pdf,
        "processo_lp_id": processo_lp_id,
    }
    if substituir:
        corpo["substituir"] = True
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/enviar_ficha_de_analise",
        json=corpo,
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
        dados.setdefault(
            "message",
            f"Falha ao enviar a ficha de análise (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def estado_relatorio_de_modulacao_bff_service(
    processo: str,
    vinculo_id: int,
) -> Dict[str, Any]:
    """Pergunta à API se o anexo e o despacho GEMOS já foram gravados."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/estado_relatorio_de_modulacao",
        json={"processo": processo, "vinculo_id": vinculo_id},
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
        dados.setdefault("message", "Falha ao consultar o relatório de modulação.")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def enviar_relatorio_de_modulacao_lp_bff_service(
    processo: str,
    vinculo_id: int,
    conteudo_pdf: str,
) -> Dict[str, Any]:
    """Encaminha o PDF do relatório de modulação para inclusão no SEI via API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/enviar_relatorio_de_modulacao",
        json={
            "processo": processo,
            "vinculo_id": vinculo_id,
            "conteudo_pdf": conteudo_pdf,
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
        dados.setdefault(
            "message",
            f"Falha ao enviar o relatório de modulação (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def enviar_despacho_gemos_bff_service(
    processo: str,
    vinculo_id: int,
    modelo: str,
    conteudo_secoes: list,
) -> Dict[str, Any]:
    """Encaminha o id do modelo e as seções editadas. A API inclui o despacho no SEI."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/enviar_despacho_gemos",
        json={
            "processo": processo,
            "vinculo_id": vinculo_id,
            "modelo": modelo,
            "conteudo_secoes": conteudo_secoes,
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
        dados.setdefault(
            "message",
            f"Falha ao enviar o despacho (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def link_documento_despacho_gemos_bff_service(
    processo: str,
    vinculo_id: int,
    protocolo_documento: str,
) -> Dict[str, Any]:
    """Pede o LinkAcesso de um evento já gravado, para citar no despacho GEMOS."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/link_documento_despacho_gemos",
        json={
            "processo": processo,
            "vinculo_id": vinculo_id,
            "protocolo_documento": protocolo_documento,
        },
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
            f"Falha ao obter o link do documento (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def buscar_dados_relatorio_de_modulacao_bff_service(
    vinculo_id: int | str,
    processo: str,
) -> Dict[str, Any]:
    """Proxy BFF: payload do PDF do relatório de modulação a partir da view de matriz."""
    if vinculo_id in (None, "", 0):
        raise ValueError("vinculo_id não informado")
    if not processo or not str(processo).strip():
        raise ValueError("processo não informado")

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError) as error:
        raise ValueError("vinculo_id deve ser numérico") from error

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_dados_relatorio_de_modulacao",
        json={"vinculo_id": vinculo_id_int, "processo": str(processo).strip()},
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
        dados.setdefault("message", "Falha ao buscar o relatório de modulação na matriz.")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def _inteiro_total_aulas(valor: Any) -> int | None:
    if isinstance(valor, bool) or valor is None or valor == "":
        return None
    try:
        numero = float(valor)
        inteiro = int(numero)
    except (TypeError, ValueError, OverflowError):
        return None
    if numero != inteiro:
        return None
    return inteiro


def _nomes_lotacoes(lotacoes: Any) -> list[str]:
    if not isinstance(lotacoes, list):
        return []
    nomes: list[str] = []
    for item in lotacoes:
        if not isinstance(item, dict):
            continue
        nome = str(item.get("LOTACAO") or "").strip()
        if nome and nome not in nomes:
            nomes.append(nome)
    return nomes


def consultar_modulacao_despacho_gemos(vinculo_id: int, processo: str) -> dict[str, Any] | None:
    """
    Dados da view de modulação usados no despacho GEMOS de professor:
    total_aulas inteiro (inclusive 0) e os nomes das lotações do vínculo.
    None quando a consulta falha ou o total não é inteiro.
    """
    try:
        resposta = buscar_dados_relatorio_de_modulacao_bff_service(vinculo_id, processo)
    except (OSError, RequestException, RuntimeError, ValueError):
        return None
    if not isinstance(resposta, dict) or resposta.get("status") != "success":
        return None
    dados = resposta.get("data")
    if not isinstance(dados, dict):
        return None
    total_aulas = _inteiro_total_aulas(dados.get("total_aulas"))
    if total_aulas is None:
        return None
    return {
        "total_aulas": total_aulas,
        "lotacoes": _nomes_lotacoes(dados.get("lotacoes")),
    }


def gerar_relatorio_de_modulacao_pdf_bytes(
    vinculo_id: int | str,
    processo: str,
    usuario: str = "",
) -> bytes:
    """Busca a view via API e gera o PDF do relatório de modulação."""
    resposta = buscar_dados_relatorio_de_modulacao_bff_service(vinculo_id, processo)
    if resposta.get("status") != "success" or not resposta.get("data"):
        mensagem = resposta.get("message") or "Não foi possível montar o relatório de modulação."
        raise RuntimeError(mensagem)
    payload = dict(resposta["data"])
    if usuario:
        payload["usuario"] = usuario
    return build_relatorio_de_modulacao_pdf(payload)


def buscar_novos_sei_fila_bff_service(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Encaminha uma etapa da busca de processos novos da fila para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/processos_atribuidos_a_mim/buscar_novos_sei",
        json=payload or {},
        timeout=40,
    )
    try:
        corpo = response.json()
    except ValueError:
        corpo = {}

    if response.ok and isinstance(corpo, dict):
        return corpo or {}

    mensagem = ""
    if isinstance(corpo, dict):
        mensagem = corpo.get("message") or ""
    if not mensagem:
        mensagem = (
            f"{response.status_code} Server Error: {response.reason} for url: {response.url}"
        )
    return {
        "status": "error",
        "message": mensagem,
        "http_status": response.status_code,
    }


def sync_processos_sei_lp_service(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Encaminha uma etapa do sync read-only da unidade SUPLIC (LP) para a API SGDP.
    """
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/sync_processos_sei",
        json=payload or {},
        timeout=40,
    )
    try:
        corpo = response.json()
    except ValueError:
        corpo = {}

    if response.ok:
        return corpo or {}

    mensagem = ""
    if isinstance(corpo, dict):
        mensagem = corpo.get("message") or ""
    if not mensagem:
        mensagem = (
            f"{response.status_code} Server Error: {response.reason} for url: {response.url}"
        )
    return {
        "status": "error",
        "message": mensagem,
        "http_status": response.status_code,
    }


def aplicar_reconciliacao_lp_bff_service(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Encaminha uma resposta do relatório ou do Reabrir da Consulta."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/aplicar_reconciliacao",
        json=payload or {},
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
        dados.setdefault(
            "message",
            f"Falha ao aplicar a reconciliação (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def voltar_para_correcao_lp_bff_service(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Encaminha a volta da linha para correção."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/voltar_para_correcao",
        json=payload or {},
        timeout=180,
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
            f"Falha ao voltar para correção (HTTP {response.status_code}).",
        )
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "success"}


def popular_processos_sei_lp_bff_service(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Encaminha uma etapa do popular da SUPLIC para a API SGDP."""
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/popular_processos_sei",
        json=payload or {},
        timeout=40,
    )
    try:
        corpo = response.json()
    except ValueError:
        corpo = {}

    if response.ok:
        return corpo or {}

    mensagem = ""
    if isinstance(corpo, dict):
        mensagem = corpo.get("message") or ""
    if not mensagem:
        mensagem = (
            f"{response.status_code} Server Error: {response.reason} for url: {response.url}"
        )
    return {
        "status": "error",
        "message": mensagem,
        "http_status": response.status_code,
    }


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


def buscar_servidor_por_termo_lp_api(termo: str, buscar_ativos: bool = True):
    """
    Proxy BFF: busca servidor por CPF ou nome na API LP.

    Request para SGDP:
        POST /api/sistema_de_licenca_premio/buscar_servidor_por_termo
        {"termo": "<termo>", "buscar_ativos": true}

    buscar_ativos false pede só vínculo com exclusão anterior a hoje.
    Returns:
        requests.Response: resposta HTTP bruta da API SGDP.
    """
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_servidor_por_termo",
        json={"termo": termo, "buscar_ativos": buscar_ativos},
        timeout=60,
    )


def buscar_dados_ficha_bff_service(
    vinculo_id: int | str,
    processo: str,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """
    Proxy BFF: retorna dados consolidados para pré-preenchimento da ficha de análise LP.

    Chama POST /api/sistema_de_licenca_premio/buscar_dados_ficha na API SGDP
    e repassa a resposta ao Portal. processo vazio é aceito (ficha sem processo).
    """
    if vinculo_id in (None, "", 0):
        raise ValueError("vinculo_id não informado")

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError) as error:
        raise ValueError("vinculo_id deve ser numérico") from error

    corpo: Dict[str, Any] = {
        "vinculo_id": vinculo_id_int,
        "processo": str(processo or "").strip(),
    }
    if processo_lp_id not in (None, ""):
        corpo["processo_lp_id"] = processo_lp_id
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_dados_ficha",
        json=corpo,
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
        dados.setdefault("message", "Falha ao buscar os dados da ficha.")
        dados["http_status"] = response.status_code
        return dados
    return dados or {}


def _corpo_api_lp(response) -> Dict[str, Any]:
    try:
        dados = response.json() if response.content else {}
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {"status": "error", "message": "Resposta inválida da API."}
    if response.status_code >= 400:
        dados.setdefault("status", "error")
        dados.setdefault("message", f"Falha na API (HTTP {response.status_code}).")
        dados["http_status"] = response.status_code
        return dados
    return dados or {"status": "error", "message": "Resposta vazia da API."}


def salvar_dados_ficha_lp_bff_service(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Encaminha os campos da ficha para a API, sem incluir documento no SEI."""
    corpo = payload or {}
    enviado: Dict[str, Any] = {
        "processo": str(corpo.get("processo") or corpo.get("numero_processo") or "").strip(),
        "vinculo_id": corpo.get("vinculo_id"),
        "tipo": corpo.get("tipo") or "",
        "gera_contrato": bool(corpo.get("gera_contrato")),
        "data_inicial_licenca": corpo.get("data_inicial_licenca") or "",
        "habilitacao": corpo.get("habilitacao") or "",
        "motivacao": corpo.get("motivacao") or "",
        "qtd_meses_concedido": corpo.get("qtd_meses_concedido"),
        "contrata": corpo.get("contrata") or "",
        "mov_nomeia": corpo.get("mov_nomeia") or "",
        "exonera": corpo.get("exonera") or "",
        "rescinde": corpo.get("rescinde") or "",
        "enquadra": corpo.get("enquadra") or "",
        "opcao": corpo.get("opcao") or "",
        "cancela_opcao": corpo.get("cancela_opcao") or "",
    }
    if corpo.get("processo_lp_id") not in (None, ""):
        enviado["processo_lp_id"] = corpo.get("processo_lp_id")
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/salvar_dados_ficha",
        json=enviado,
        timeout=60,
    )
    return _corpo_api_lp(response)


def _ids_averbacoes_do_pdf(form_data: Dict[str, Any], vinculo_id: int) -> list | None:
    """Ids das averbações do PDF. None = ainda não houve escolha."""
    processo = str(form_data.get("processo") or form_data.get("numero_processo") or "").strip()
    if processo:
        resposta = buscar_dados_ficha_bff_service(
            vinculo_id,
            processo,
            form_data.get("processo_lp_id"),
        )
        if resposta.get("status") != "success":
            mensagem = resposta.get("message") or "Falha ao buscar as averbações confirmadas."
            raise RuntimeError(mensagem)
        bruto = (resposta.get("data") or {}).get("ocorrencias_confirmadas_json")
        if not isinstance(bruto, dict) or "averbacoes" not in bruto or bruto.get("averbacoes") is None:
            return None
        valor = bruto.get("averbacoes")
        return valor if isinstance(valor, list) else []

    if "averbacoes_ids" not in form_data or form_data.get("averbacoes_ids") is None:
        return None
    valor = form_data.get("averbacoes_ids")
    return valor if isinstance(valor, list) else []


def _filtrar_afastamentos_do_processo(
    afastamentos: list,
    vinculo_id: int | str,
    processo: str,
    processo_lp_id: Any = None,
) -> list:
    """Com processo, a tabela do PDF usa só o que entra no cálculo com os ids gravados."""
    resposta = buscar_dados_ficha_bff_service(vinculo_id, processo, processo_lp_id)
    if resposta.get("status") != "success":
        mensagem = resposta.get("message") or "Falha ao buscar as ocorrências confirmadas."
        raise RuntimeError(mensagem)

    bruto = (resposta.get("data") or {}).get("ocorrencias_confirmadas_json")
    ids = []
    if isinstance(bruto, dict):
        ids = bruto.get("afastamentos") or []
    return filtrar_ocorrencias_do_calculo(afastamentos, ids)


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

def buscar_conflitos_afastamentos_service(processo) -> Dict[str, Any]:
    """Encaminha a busca de conflitos com outros afastamentos para a API SGDP."""
    
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_conflitos_afastamentos",
        json={"processo": processo}
    )
    response.raise_for_status()
    return response.json() or {}

def atualizar_registro_mensagem_de_conflito_service(id_processo, alerta):

    resposta_lancamento = {
        "lancado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "resposta_lancamento": alerta,
        "resultado": "erro",
        "usuario": session["usuario"]["id"],
    }

    requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/atualizar_status_lancamento",
        headers={"Content-Type": "application/json"},
        json={
            "id": id_processo,
            "resposta_lancamento": resposta_lancamento
        }
    )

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


def buscar_lp_averbacoes_calculo_service(vinculo_id: int | str) -> Dict[str, Any]:
    """Encaminha a busca de averbações LP para a API SGDP."""
    vinculo_id_int = _vinculo_id_int(vinculo_id)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_averbacoes",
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

def _qtd_licencas_da_ficha(form_data: Dict[str, Any]):
    """Zero permanece zero. Em branco cai no outro campo, se houver."""
    informado = form_data.get("qtd_meses_concedido")
    if informado in (None, ""):
        informado = form_data.get("qtd_licencas")
    if informado in (None, ""):
        return ""
    return informado


def gerar_ficha_de_analise_pdf_bytes(form_data: Dict[str, Any], vinculo_id: int | str) -> bytes:
    """Gera os bytes do PDF da ficha de análise."""
    return build_ficha_de_analise_pdf(montar_dados_ficha_de_analise(form_data, vinculo_id))


def montar_dados_ficha_de_analise(form_data: Dict[str, Any], vinculo_id: int | str) -> Dict[str, Any]:
    """
    Monta os dados da ficha de análise, usados no PDF e na página da Análise Final.

    Busca dados do servidor, afastamentos, averbações e quinquênios via API.
    Campos como idade, nomeia, tipo, qtd_licencas, data_inicial_licenca,
    numero_evento e analista vêm do form_data (preenchidos pelo template ou
    injetados pela rota a partir da sessão).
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
        "cre",
        "cargo_atual",
    ]
    campos_faltantes = [campo for campo in campos_obrigatorios if not servidor_data.get(campo)]
    if campos_faltantes:
        raise RuntimeError(
            "Falha ao compor a ficha: dados obrigatórios do servidor ausentes: "
            + ", ".join(campos_faltantes)
        )

    vinculo_id_int = int(vinculo_id)

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo",
        json={"vinculo_id": vinculo_id_int},
        timeout=60,
    )
    response.raise_for_status()
    resposta = response.json() or {}
    if resposta.get("status") != "success":
        raise RuntimeError(resposta.get("message") or "Falha ao buscar afastamentos.")

    afastamentos = resposta.get("data") or []
    processo = str(form_data.get("processo") or form_data.get("numero_processo") or "").strip()
    if processo:
        afastamentos = _filtrar_afastamentos_do_processo(
            afastamentos,
            vinculo_id_int,
            processo,
            form_data.get("processo_lp_id"),
        )

    response_averb = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_averbacoes",
        json={"vinculo_id": vinculo_id_int},
        timeout=60,
    )
    response_averb.raise_for_status()
    resposta_averb = response_averb.json() or {}
    if resposta_averb.get("status") != "success":
        raise RuntimeError(resposta_averb.get("message") or "Falha ao buscar averbações.")

    averbacoes = selecionar_averbacoes(
        resposta_averb.get("data") or [],
        _ids_averbacoes_do_pdf(form_data, vinculo_id_int),
    )

    # Quinquênios — a API devolve status_q; o PDF usa status
    try:
        resposta_quinquenios = buscar_quinquenios_calculo_service(vinculo_id_int)
        quinquenios_brutos = resposta_quinquenios.get("data") or []
    except Exception:
        quinquenios_brutos = []

    quinquenios = []
    for item in quinquenios_brutos:
        if not isinstance(item, dict):
            continue
        quinquenio = dict(item)
        quinquenio["status"] = quinquenio.get("status") or quinquenio.get("status_q") or ""
        quinquenio["usufruida"] = bool(quinquenio.get("usufruida"))
        quinquenios.append(quinquenio)

    # Interrompido não conta em nenhum dos totais. Status como
    # "SUSPENSO - ADQUIRIDO" continua contando.
    validos = [
        q for q in quinquenios
        if "INTERROMPIDO" not in str(q.get("status") or "").upper()
    ]
    total_usufruidos = sum(1 for q in validos if q.get("usufruida"))
    total_nao_usufruidos = len(validos) - total_usufruidos

    dados: Dict[str, Any] = {
        "data_referencia": datetime.now().strftime("%d/%m/%Y"),
        "numero_processo": form_data.get("numero_processo"),
        "numero_evento": form_data.get("numero_evento") or "",
        "vinculo": (
            servidor_data.get("vinculo")
            or form_data.get("vinculo")
            or ""
        ),
        "nome": servidor_data["nome"],
        "data_nascimento": servidor_data["data_nascimento"],
        "cpf": servidor_data["cpf"],
        "lotacao": servidor_data["lotacao"],
        "habilitacao": form_data.get("habilitacao") or "",
        "cre": servidor_data["cre"],
        "cargo_atual": servidor_data["cargo_atual"],
        "data_inicio_vinculo": servidor_data.get("data_inicio_vinculo"),
        "data_fim_vinculo": servidor_data.get("data_fim_vinculo") or "",
        # Campos auto-preenchidos via formulário (banco ou analista)
        "idade": form_data.get("idade") or "",
        "nomeia": (
            form_data.get("mov_nomeia")
            or form_data.get("nomeia")
            or servidor_data.get("data_inicio_vinculo")
            or ""
        ),
        "tipo": form_data.get("tipo") or "",
        "data_inicial_licenca": form_data.get("data_inicial_licenca") or "",
        "qtd_licencas": _qtd_licencas_da_ficha(form_data),
        # Campos do analista
        "motivacao": form_data.get("motivacao"),
        "processo_aposentadoria": form_data.get("processo_aposentadoria"),
        "contrata": form_data.get("contrata"),
        "exonera": form_data.get("exonera"),
        "rescinde": form_data.get("rescinde"),
        "enquadra": form_data.get("enquadra"),
        "opcao": form_data.get("opcao"),
        "cancela_opcao": form_data.get("cancela_opcao"),
        "afastamento_gera_contrato": bool(form_data.get("gera_contrato")),
        # Analista (injetado pela rota a partir da sessão)
        "analista_nome": form_data.get("analista_nome") or "",
        "analista_cargo": form_data.get("analista_cargo") or "",
        # Dados buscados via API
        "afastamentos": afastamentos,
        "averbacoes": averbacoes,
        "quinquenios": quinquenios,
        "quinquenios_usufruidos": str(total_usufruidos),
        "quinquenios_nao_usufruidos": str(total_nao_usufruidos),
    }

    # Cargo já formatado pela API em /api/sistema_de_licenca_premio/buscar_dados_ficha.
    resposta_ficha = buscar_dados_ficha_bff_service(
        vinculo_id_int,
        processo,
        form_data.get("processo_lp_id"),
    )
    if resposta_ficha.get("status") == "success":
        dados_ficha = resposta_ficha.get("data") or {}
        dados["cargo_ficha"] = dados_ficha.get("cargo_atual") or ""
        # ProcessoLP.data_inicio (SGDP_SISTEMA_LP_PROCESSOS), em YYYY-MM-DD.
        dados["data_inicio"] = dados_ficha.get("data_inicio") or ""
        # Mesmos campos do card Servidor da página da ficha.
        dados["data_prevista_aposentadoria"] = dados_ficha.get("data_prevista_aposentadoria") or ""
        dados["data_retroativa_aposentadoria"] = dados_ficha.get("data_retroativa_aposentadoria") or ""
        dados["rotulo_data_aposentadoria"] = rotulo_data_publicacao_aposentadoria(
            dados["data_prevista_aposentadoria"]
        )
        lap = dados_ficha.get("informacoes_lap")
        dados["informacoes_lap"] = lap if isinstance(lap, dict) else {}

    dados["averbacao"] = calcular_averbacao_formatada(averbacoes)
    dados["afastamento_soma"] = calcular_afastamento_soma_formatada(afastamentos)
    fim_servico = fim_inclusivo_tempo_servico(
        _parse_data_pdf(dados.get("data_fim_vinculo")),
        _parse_data_pdf(dados.get("data_retroativa_aposentadoria")),
        _parse_data_pdf(dados.get("data_prevista_aposentadoria")),
    )
    dados["tempo_total"] = calcular_tempo_total_formatado(
        dados["data_inicio_vinculo"],
        dados["data_referencia"],
        averbacoes,
        fim_servico,
    )
    return dados

def buscar_registros_automaçoes():
    """
    Busca os registros que aguardam a automação 
    """
    try:
        
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_licenca_premio/processos_automacao', headers={"Content-Type": "application/json"})
        return response.json()

    except Exception as e:
        return {"status": "error", "message": f"Não foi possível buscar os registros da página de automações. - Erro no portal: {str(e)}"}


def incluir_despachos_e_prints(ids: list, bloco: str):
    """
    Função responsável por incluir os prints, despachos e encaminhar os processos selecionados
    """
    # Busca os dados dos processos
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_licenca_premio/dados_processos_automacao', headers={"Content-Type": "application/json"}, json={"ids": ids})
    data = response.json()

    if data["status"] == "error":
        return data

    caminho_base = Path(r"Z:\SUPGDP\SISTEMA_SGDP\licenca_premio\prints").resolve()
    caminho_template = Path(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\despacho_sgdp_conclusivo.html")
    idUnidade = 11159  # GEFOP

    # Lê o template HTML uma única vez fora do loop
    with open(caminho_template, "r", encoding="utf-8") as f:
        corpoTexto = f.read()

    for processo in data["dados_processos"]:
        try:
            if not processo["eventos_json"]["rhnet"]["resultado"] == "sucesso" or processo["eventos_json"]["conclusivo"]["resultado"] == "sucesso":
                continue

            numero_processo = processo["processo"]
            prints = processo["eventos_json"]["rhnet"]["prints"]

            # Verifica se o processo está aberto
            response_consultar = requisicao_consultar_processo(idUnidade, numero_processo, SinRetornarUnidadesProcedimentoAberto='S')
            aberto = False
            
            response_consultar_processo = response_consultar.json()
            status_consultar_processo = response_consultar_processo.get("status", "").lower()

            # Verifica se deu certo
            if status_consultar_processo not in ["success", "sucesso"]:
                mensagem_erro = response_consultar_processo.get("message")
                processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"Erro ao consultar o processo - {mensagem_erro}"
                raise Exception(f"Erro ao consultar processo: {mensagem_erro}")
            
            for unidade in response_consultar_processo['data']['UnidadesProcedimentoAberto']:
                if str(idUnidade) == unidade['Unidade']['IdUnidade']:
                    aberto = True
                    break
                
            # Se não está aberto, ele reabre na unidade
            if not aberto:
                requisicao_reabrir_processo(idUnidade, numero_processo)            
            
            # ------------------ Inserir os prints ------------------

            for index, p in enumerate(prints):
                
                # Verifica se o print já foi inserido no SEI
                if p.get("evento"):
                    continue

                # Separa os valores mais importantes
                caminho = p["caminho"]
                nome_arvore = f"Anexo Inclusão RH {index + 1}"
                nome_arquivo = pegar_nome_arquivo(caminho)

                # Inclui o print
                resposta_anexo = requisicao_incluir_anexo(idUnidade, "R", numero_processo, '14184', nome_arquivo, nome_arvore, caminho)

                resposta_anexo_data = resposta_anexo.json()
                status_incluir_anexo = resposta_anexo_data.get("status", "").lower()
                
                # Verifica se deu certo
                if status_incluir_anexo not in ["success", "sucesso"]:
                    mensagem_erro = resposta_anexo_data.get("message", "Erro ao incluir print.")
                    processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"Erro ao incluir print no processo - {mensagem_erro}"
                    raise Exception(f"Erro ao incluir print no processo: {mensagem_erro}")

                processo["eventos_json"]["rhnet"]["prints"][index]["evento"] = resposta_anexo_data["data"]["DocumentoFormatado"]
                processo["eventos_json"]["rhnet"]["prints"][index]["link"] = resposta_anexo_data["data"]["LinkAcesso"]
                atualizar_registro(processo["id"], processo["eventos_json"])

            # ------------------ Remover arquivos locais após upload ------------------

            for p in prints:
                arquivo_print = Path(p["caminho"]).resolve()
                if caminho_base in arquivo_print.parents and arquivo_print.is_file():
                    arquivo_print.unlink(missing_ok=True)

            if numero_processo:
                pasta = (caminho_base / numero_processo / str(processo['vinculo'])).resolve()
                if caminho_base in pasta.parents and pasta.is_dir():
                    try:
                        pasta.rmdir()
                    except OSError:
                        pass

            # ------------------ Inserir o documento ------------------

            funcao_despacho = str(processo.get("funcao") or "").strip()
            if not funcao_despacho:
                corpoTexto = remover_paragrafo_funcao(corpoTexto)

            # Tira as quebras de linha (\n) da string
            corpoTextoProcessado = corpoTexto.replace("\n", "")
            
            # Busca o link do evento do despacho concessório
            response_concessorio = requisicao_consultar_documento(idUnidade, processo['eventos_json']['evento_despacho_concessorio'])
            response_concessorio_data = response_concessorio.json()
            if "error" in response_concessorio_data["status"]:
                mensagem_erro = response_concessorio_data.get("message", "Não foi possível obter o link do documento.")
                processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"Não foi possível obter o link do documento de concessão no SEI. - {mensagem_erro}"
                raise Exception("Erro: Não foi possível obter o link do documento de concessão no SEI.")
            link_concessorio = response_concessorio_data['data']['LinkAcesso']
            tag_concessorio = f'<a target="_blank" rel="noopener noreferrer" href="{link_concessorio}">{processo["eventos_json"]["evento_despacho_concessorio"]}</a>'

            # Substitui os placeholders
            corpoTextoProcessado = corpoTexto.replace("@nome_servidor@", processo['nome'])
            corpoTextoProcessado = corpoTextoProcessado.replace("@cpf@", processo['cpf'])
            corpoTextoProcessado = corpoTextoProcessado.replace(
                "@cargo@",
                formatar_cargo_ficha(processo.get("cargo"), processo.get("nivel_salarial")),
            )
            if funcao_despacho:
                corpoTextoProcessado = corpoTextoProcessado.replace("@funcao@", funcao_despacho)
            corpoTextoProcessado = corpoTextoProcessado.replace("@vinculo@", str(processo['vinculo']))
            corpoTextoProcessado = corpoTextoProcessado.replace("@lotacao@", processo['lotacao'])
            corpoTextoProcessado = corpoTextoProcessado.replace("@qtd_meses@", str(processo['qtd_meses_concedido']))
            corpoTextoProcessado = corpoTextoProcessado.replace("@evento_concessorio@", tag_concessorio)

            # Gera a string de datas de gozo
            datas_gozo = gerar_datas_de_gozo(
                processo["qtd_meses_concedido"],
                processo["data_inicial_gozo"],
                processo.get("quinquenios"),
            )
            corpoTextoProcessado = corpoTextoProcessado.replace("@periodos_gozo@", datas_gozo)

            # Inclui os eventos dos prints
            tags_prints = gerar_tag_prints(prints)
            corpoTextoProcessado = corpoTextoProcessado.replace("@prints@", tags_prints)

            # Inlcui o documento no processo
            response_incluir = requisicao_incluir_despacho(idUnidade, numero_processo, processo['nome'], "", corpoTextoProcessado, "")
            response_incluir_data = response_incluir.json()
            status_incluir = response_incluir_data.get("status", "").lower()

            if not status_incluir in ["success", "sucesso"]:
                mensagem_erro = response_incluir_data.get("message", "Erro ao incluir print no processo.")
                processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"Não foi possível gerar o despacho conclusivo - {mensagem_erro}"
                raise Exception(f"Não foi possível gerar o despacho conclusivo - {mensagem_erro}")    

            # Incluir em bloco de assinatura
            response_incluir_doc_bloco = requisicao_incluir_documento_bloco(idUnidade, bloco, response_incluir_data['data']['DocumentoFormatado'])
            response_incluir_bloco = response_incluir_doc_bloco.json()
            status_incluir_bloco = response_incluir_bloco.get("status", "").lower()

            if not status_incluir_bloco in ["success", "sucesso"]:
                mensagem_erro = response_incluir_bloco.get("message", "Erro ao incluir documento no bloco.")
                processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"Não foi possível incluir o despacho conclusivo no bloco {bloco} - {mensagem_erro}"
                raise Exception(f"Não foi possível incluir o despacho conclusivo no bloco {bloco} - {mensagem_erro}")
            
            # Define os valores no JSON
            processo["eventos_json"]["conclusivo"]["resposta_lancamento"] = f"O despacho foi criado e inserido no bloco {bloco} com sucesso!"
            processo["eventos_json"]["conclusivo"]["resultado"] = "sucesso"
            processo["eventos_json"]["conclusivo"]["usuario"] = session["usuario"]["id"]
            processo["eventos_json"]["conclusivo"]["gerado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            processo["eventos_json"]["conclusivo"]["link"] = response_incluir_data['data']['LinkAcesso']
            processo["eventos_json"]["conclusivo"]["evento"] = response_incluir_data['data']['DocumentoFormatado']
            processo["eventos_json"]["conclusivo"]["bloco"] = bloco
            
            atualizar_registro(processo['id'], processo["eventos_json"])
            
        except Exception as e:
            logging.error(f"{str(e)} \n {traceback.format_exc()}")
            atualizar_registro(processo['id'], processo["eventos_json"])
            continue

    return {"status": "success", "message": "Automação do despacho conclusivo finalizada com sucesso!"}


def verificar_assinaturas_e_encaminhar(ids: list):
    """
    Serviço responsável por verificar se o documento está assinado e encaminhar para ciência
    """
    # Busca os dados dos processos
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_licenca_premio/dados_processos_automacao', headers={"Content-Type": "application/json"}, json={"ids": ids})
    data = response.json()

    if data["status"] == "error":
        return data

    idUnidade = 11159 # GEFOP

    for processo in data["dados_processos"]:
        try:
            if not processo["eventos_json"]["rhnet"]["resultado"] == "sucesso" and not processo["eventos_json"]["conclusivo"]["resultado"] == "sucesso":
                continue

            numero_processo = processo["processo"]
            evento_conclusivo = processo["eventos_json"]["conclusivo"]["evento"]
            bloco = processo["eventos_json"]["conclusivo"]["bloco"]
            assinatura = processo["eventos_json"]["conclusivo"].setdefault("assinatura", {})

            # Verifica se o processo está aberto
            response_consultar = requisicao_consultar_processo(idUnidade, processo['processo'], SinRetornarUnidadesProcedimentoAberto='S')
            aberto = False
            
            response_consultar_processo = response_consultar.json()
            status_consultar_processo = response_consultar_processo.get("status", "").lower()

            # Verifica se deu certo
            if status_consultar_processo not in ["success", "sucesso"]:
                mensagem_erro = response_consultar_processo.get("message")
                assinatura["resposta_assinatura"] = f"Erro ao consultar o processo - {mensagem_erro}"
                raise Exception(f"Erro ao consultar processo: {mensagem_erro}")
            
            for unidade in response_consultar_processo['data']['UnidadesProcedimentoAberto']:
                if str(idUnidade) == unidade['Unidade']['IdUnidade']:
                    aberto = True
                    break
                
            # Se não está aberto, ele reabre na unidade
            if not aberto:
                requisicao_reabrir_processo(idUnidade, numero_processo)

            response_consultar_documento = requisicao_consultar_documento(idUnidade, processo["eventos_json"]["conclusivo"]["evento"], sinRetornarAssinaturas="S")
            dados_documento = response_consultar_documento.json()
            status_consultar_documento = dados_documento.get("status", "").lower()
            
            # Verifica se deu certo
            if status_consultar_documento not in ["success", "sucesso"]:
                mensagem_erro = dados_documento.get("message")
                assinatura["resposta_assinatura"] = f"Erro ao consultar o documento - {mensagem_erro}"
                raise Exception(f"Erro ao consultar documento: {mensagem_erro}")
            
            if len(dados_documento["data"]["Assinaturas"]) == 0:
                assinatura["resposta_assinatura"] = f"Documento conclusivo não está assinado!"
                atualizar_registro(processo['id'], processo["eventos_json"])
                continue

            assinaturas= dados_documento["data"]["Assinaturas"]

            assinatura["resposta_assinatura"] = f"Documento assinado, porém ainda não encaminhado."
            assinatura["assinaturas"] = assinaturas

            # Retira o processo do bloco
            retirar_documento_bloco = requisicao_retirar_documento_bloco(idUnidade, bloco, evento_conclusivo)
            response_retirar_documento_bloco = retirar_documento_bloco.json()
            status_retirar_documento_bloco = response_retirar_documento_bloco.get("status", "").lower()

            if not status_retirar_documento_bloco in ["success", "sucesso"]:
                if not "não consta no bloco" in response_retirar_documento_bloco["traceback"]:
                    mensagem_erro = response_retirar_documento_bloco.get("message", f"Erro ao retirar o documento do bloco")
                    assinatura["resposta_assinatura"] = f"Documento assinado, porém erro ao retirar o documento conclusivo do bloco {bloco} - {mensagem_erro}"
                    raise Exception(f"Erro ao retirar o documento conclusivo do bloco {bloco} - {mensagem_erro}")
            
            # Encaminha o processo 
            unidades = ['6627'] # SUCA

            # Se a unidade superior for o gabinete, encaminha para a regional:
            if processo["mdl_superior"] == '405' or processo["cre"] == "CENTRALIZADA":
                unidades.append(f'{int(processo['mdl'])}')
            else:
                unidades.append(f'{int(processo["mdl_superior"])}')
            
            # Faz o encaminhamento do processo para as unidades respectivas
            response_enviar = requisicao_enviar_processo(idUnidade, numero_processo, unidades, SinManterAbertoUnidade="N")
            response_enviar_data = response_enviar.json()
            status_enviar = response_enviar_data.get("status", "").lower()

            if not status_enviar in ["success", "sucesso"]:
                mensagem_erro = response_enviar_data.get("message", "Erro ao encaminhar o processo.")
                assinatura["resposta_assinatura"] = f"Documento assinado, porém ainda não encaminhado - {mensagem_erro}"
                raise Exception(f"Não foi possível encaminhar o processo - {mensagem_erro}")

            assinatura["resposta_assinatura"] = "O despacho foi assinado e encaminhado com sucesso!"
            atualizar_registro(processo['id'], processo["eventos_json"])

        except Exception as e:
            logging.error(f"{str(e)} \n {traceback.format_exc()}")
            atualizar_registro(processo['id'], processo["eventos_json"])
            continue

    return {"status": "success", "message": "Conferência de assinatura e encaminhamento de processos concluído."}

def atualizar_registro(id: str, evento_json: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_licenca_premio/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "eventos_json": evento_json
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            raise Exception(f"Não foi possível atualizar o registro no banco de dados - {data["message"]}")
        
        return True
            
    except Exception as e:
        raise Exception(f"Não foi possível atualizar o registro no banco de dados - {str(e)}")


def pegar_nome_arquivo(caminho: str):
    """
    Função que devolve somente o nome do arquivo com base em um caminho informado.
    """

    arquivo = Path(caminho)

    if not arquivo.exists():
        raise Exception("Não foi possível encontrar o arquivo do print.")

    return arquivo.name


def gerar_datas_de_gozo(qtd_meses: int, data_inicio, quinquenios=None):
    """
    Intervalos de gozo a partir da data inicial.
    A primeira fatia fecha o quinquênio já aberto, quando houver.
    """
    try:
        from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
            duracoes_periodos_gozo,
        )

        data_inicio = datetime.strptime(data_inicio, "%d/%m/%Y").date()
        duracoes = duracoes_periodos_gozo(qtd_meses, quinquenios)

        # Gera cada período no formato "dd/mm/aaaa a dd/mm/aaaa"
        periodos = []
        for meses in duracoes:
            data_fim = data_inicio + relativedelta(months=meses)
            periodos.append(f"{data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}")
            data_inicio = data_fim + relativedelta(days=1)

        if not periodos:
            return ""

        # Junta os períodos: "de X a Y, de Z a W e de K a L"
        if len(periodos) == 1:
            return f"de {periodos[0]}"

        return "de " + ", de ".join(periodos[:-1]) + f" e de {periodos[-1]}"
    
    except Exception as e:
        raise Exception(f"Não foi possível gerar os períodos de gozo para o despacho conclusivo. - {str(e)}")


def gerar_tag_prints(prints: list):
    """
    Função responsável por gerar a tag html dos prints que foram anexados no processo.
    """
    tags = [
        f'<a target="_blank" rel="noopener noreferrer" href="{p["link"]}">{p["evento"]}</a>'
        for p in prints
    ]

    if len(tags) == 1:
        return tags[0]

    return ", ".join(tags[:-1]) + f" e {tags[-1]}"

def inserir_sei_documento_indeferido_service(id_requerimento: int | str, nro_processo: int | str, modelo: str, interessado: str, interessado_corpo: str):
    try:
        nro_processo = int(nro_processo)
        id_requerimento = int(id_requerimento)
        
        response = requisicao_incluir_despacho(idUnidade=UNIDADE_SUPLIC, processo=nro_processo, nome=interessado, assunto=interessado_corpo, corpoTexto=modelo, assinatura="")
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível gerar o despacho da progressão no processo do servidor.")
        data = response.get("data")
        evento_despacho_indeferido = int(data.get("DocumentoFormatado"))

        # Atualiza os eventos com o evento do despacho de indeferimento
        response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo, evento_despacho_indeferido=evento_despacho_indeferido)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar os dados dos eventos do JSON do requerimento.")

        # Encaminha o processo de volta para a regional, mantendo o processo aberto na SUPLIC
        # response = read_id_unidade_retornar_processo_service(nro_processo=nro_processo)
        # if response.get("status") != "success":
        #    raise ConnectionError("Não foi possível ler o vínculo de qual servidor o requerimento encontra-se atrelado.")
        #id_unidade = response.get("data").get("mdl")

        # response = requisicao_enviar_processo(idUnidade=UNIDADE_SUPLIC, protocoloProcedimento=nro_processo, unidadesDestino=[str(id_unidade)], SinManterAbertoUnidade="S")
        # response = response.json()
        # if response.get("status") != "success":
        #    raise ConnectionError("Não foi possível enviar o processo a unidade de origem (regional).")

        # Atualiza o status do requerimento como concluído
        response = update_status_requerimento_service(id_requerimento=id_requerimento, nro_processo=nro_processo, status_requerimento=12)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar o status do requerimento como concluído (indeferido).")

    except Exception as e:
        logging.error("Service error: inserir_sei_documento_indeferido_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Despacho de indeferimento do requerimento incluído no processo com sucesso!", "data": evento_despacho_indeferido}


def update_eventos_json_processos_service(id_requerimento: int, nro_processo: int, evento_requerimento: int = None, evento_despacho_suplic: int = None, evento_certidao_corset: int = None, evento_despacho_gemos: int = None, evento_anexo_gemos: int = None, evento_ficha_analise: int = None, evento_despacho_concessorio: int = None, evento_despacho_indeferido: int = None, evento_prints: int = None, bloco_despacho_concessorio_superintendente: dict = None, bloco_despacho_concessorio_gerente_secretaria: dict = None, rhnet: dict = None, conclusivo: dict = None) -> dict:
    try:
        response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/update_eventos_json_processos",
                                        json={
                                            "id_requerimento": id_requerimento,
                                            "nro_processo": nro_processo,
                                            "evento_requerimento": evento_requerimento,
                                            "evento_despacho_suplic": evento_despacho_suplic,
                                            "evento_certidao_corset": evento_certidao_corset,
                                            "evento_despacho_gemos": evento_despacho_gemos,
                                            "evento_anexo_gemos": evento_anexo_gemos,
                                            "evento_ficha_analise": evento_ficha_analise,
                                            "evento_despacho_concessorio": evento_despacho_concessorio,
                                            "evento_despacho_indeferido": evento_despacho_indeferido,
                                            "evento_prints": evento_prints,
                                            "bloco_despacho_concessorio_superintendente": bloco_despacho_concessorio_superintendente,
                                            "bloco_despacho_concessorio_gerente_secretaria": bloco_despacho_concessorio_gerente_secretaria,
                                            "rhnet": rhnet,
                                            "conclusivo": conclusivo
                                        },
                                        timeout=300
                                    )
        response = response.json()

    except Exception as e:
        logging.error("Service error: update_eventos_json_processos. Erro: %s", e)
        raise
    else:
        return response


def update_status_requerimento_service(id_requerimento: int, nro_processo: int, status_requerimento: int) -> dict:
    try:
        id_requerimento = int(id_requerimento)
        nro_processo = int(nro_processo)
        status_requerimento = int(status_requerimento)

        response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/update_status_requerimento",
                                        json={
                                            "id_requerimento": id_requerimento,
                                            "nro_processo": nro_processo,
                                            "status_requerimento": status_requerimento
                                        },
                                        timeout=300)
        response = response.json()

    except Exception as e:
        logging.error("Service error: update_eventos_json_processos. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return response


def read_id_unidade_retornar_processo_service(nro_processo: int) -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/read_id_unidade_retornar_processo",
                                        params={
                                            "nro_processo": nro_processo
                                        },
                                        timeout=300
                                    )
        response = response.json()

    except Exception as e:
        logging.error("Service error: update_eventos_json_processos. Erro: %s", e)
        raise
    else:
        return response


def read_detalhes_requerimento_indefericao_doc_service(id_requerimento: int, nro_processo: int) -> dict:
    try:
        nro_processo = int(nro_processo)
        id_requerimento = int(id_requerimento)

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/read_detalhes_requerimento_indefericao_doc",
                                        params={
                                            "nro_processo": nro_processo,
                                            "id_requerimento": id_requerimento
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível buscar os detalhes do processo de requerimento em questão.")
        dados_requerimento = response.get("data")
        dados_requerimento["eventos_json"] = json.loads(dados_requerimento["eventos_json"])

        response = requisicao_consultar_documento(idUnidade=15916, protocoloDocumento=dados_requerimento["eventos_json"]["evento_certidao_corset"], sinRetornarPublicacao="S", sinRetornarCampos="S")
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar os dados da certidão realizada pela CORSET.")
        data = response.get("data")
        dados_requerimento["certidao_corset"] = {
            "numero_certidao": data.get("Numero"),
            "data_certidao": data.get("Data")
        }

        response = requisicao_consultar_documento(idUnidade=15916, protocoloDocumento=dados_requerimento["eventos_json"]["evento_despacho_suplic"], sinRetornarPublicacao="S", sinRetornarCampos="S")
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar os dados do despacho da SUPLIC.")
        data = response.get("data")
        dados_requerimento["despacho_suplic"] = {
            "numero_despacho": data.get("Numero"),
            "evento_sei": dados_requerimento.get("eventos_json").get("evento_despacho_suplic")
        }

        periodos_quinquenios_usufruidos = [quinquenio for quinquenio in dados_requerimento["quinquenios_periodos"] if quinquenio["usufruida"] == True]
        _periodo = ""
        for ui, quinquenio in enumerate(periodos_quinquenios_usufruidos):
            fim = quinquenio["fim"]
            inicio = quinquenio["inicio"]
            if ui == 0:
                _periodo = _periodo + f"de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
            else:
                _periodo = _periodo + f"; de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
        dados_requerimento["periodos_quinquenios_usufruidos"] = _periodo


        periodos_quinquenios_nao_usufruidos = [quinquenio for quinquenio in dados_requerimento["quinquenios_periodos"] if quinquenio["usufruida"] == False]
        _periodo = ""
        for ui, quinquenio in enumerate(periodos_quinquenios_nao_usufruidos):
            fim = quinquenio["fim"]
            inicio = quinquenio["inicio"]
            if ui == 0:
                _periodo = _periodo + f"de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
            else:
                _periodo = _periodo + f"; de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
        dados_requerimento["periodos_quinquenios_nao_usufruidos"] = _periodo

        _periodo = ""
        for ui, quinquenio in enumerate(dados_requerimento["quinquenios_periodos"]):
            fim = quinquenio["fim"]
            inicio = quinquenio["inicio"]
            if ui == 0:
                _periodo = _periodo + f"de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
            else:
                _periodo = _periodo + f"; de ínicio na data {inicio[8:]}/{inicio[5:7]}/{inicio[:4]} até a data {fim[8:]}/{fim[5:7]}/{fim[:4]}"
        dados_requerimento["periodos_quinquenios_totais"] = _periodo

        dt_inicio_vinculo = datetime.strptime(dados_requerimento["dt_inicio_vinculo"], "%a, %d %b %Y %H:%M:%S %Z").date()
        dados_requerimento["dt_inicio_vinculo"] = dt_inicio_vinculo.strftime("%d/%m/%Y")

    except Exception as e:
        logging.error("Service error: read_detalhes_requerimento_indefericao_doc_servic. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Despacho de indeferimento do requerimento incluído no processo com sucesso!", "data": dados_requerimento}


def lista_requerimentos_analise_sgdp_service(pagina_requerimentos: int, filtros_query: list = [], nro_processo: int = None, tamanho_per_page: int = 11) -> dict:
    try:
        pagina_requerimentos = int(pagina_requerimentos)
        tamanho_per_page = int(tamanho_per_page)
        if nro_processo:
            nro_processo = int(nro_processo)
            pagina_requerimentos = 1

        filtros_atribuidos = [re.sub(r"^.*?-", "", item) for item in filtros_query if item.startswith("atribuidos")] if filtros_query else []
        filtros_cre = [re.sub(r"^.*?-", "", item) for item in filtros_query if item.startswith("coordenacao")] if filtros_query else []
        filtros_status = [re.sub(r"^.*?-", "", item) for item in filtros_query if item.startswith("status")] if filtros_query else []
        filtros_cargos = [re.sub(r"^.*?-", "", item) for item in filtros_query if item.startswith("cargos")] if filtros_query else []

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/lista_requerimentos_analise_sgdp",
                                        params={
                                            "pagina_requerimentos": pagina_requerimentos,
                                            "tamanho_per_page": tamanho_per_page,
                                            "nro_processo": nro_processo,
                                            "filtros_atribuidos": json.dumps(filtros_atribuidos),
                                            "filtros_cre": json.dumps(filtros_cre),
                                            "filtros_status": json.dumps(filtros_status),
                                            "filtros_cargos": json.dumps(filtros_cargos)
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível buscar os detalhes do processo de requerimento em questão.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: lista_requerimentos_analise_sgdp_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Lista de requerimentos aguardando análise da SGDP buscada com sucesso!", "data": data}


def _gozo_para_campo(valor) -> str:
    """Converte a data de gozo da API para o input date. Vazio permanece vazio."""
    if not valor:
        return ""
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d")
    texto = str(valor).strip()
    for formato in ("%a, %d %b %Y %H:%M:%S %Z", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
        except ValueError:
            continue
    if len(texto) >= 10 and texto[4] == "-" and texto[7] == "-":
        return texto[:10]
    return ""


def read_analise_sgdp_detalhes_service(
    nro_processo_servidor: int | str = None,
    vinculo_servidor: int | str = None,
    processo_lp_id: int | str = None,
) -> dict:
    try:
        params = {}
        if processo_lp_id not in (None, ""):
            params["processo_lp_id"] = int(processo_lp_id)
        else:
            params["nro_processo_servidor"] = int(nro_processo_servidor)
            params["vinculo_servidor"] = int(vinculo_servidor)
        if nro_processo_servidor not in (None, ""):
            nro_processo_servidor = int(nro_processo_servidor)

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/analise_sgdp_detalhes",
                                        params=params,
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível buscar os detalhes do requerimento em questão - 01.")
        data = response.get("data")

        response = read_analista_requerimento_service(id_requerimento=data.get("analista_id_requerimento"))
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível buscar os detalhes do requerimento em questão - 02.")
        data["usuario_atribuido"] = response.get("data")

        corpo_sei = {}
        try:
            response = requisicao_consultar_processo(
                idUnidade=UNIDADE_SUPLIC,
                protocoloProcedimento=nro_processo_servidor,
            )
            parsed = response.json()
            if isinstance(parsed, dict) and parsed.get("status") == "success":
                corpo_sei = parsed
        except Exception:
            corpo_sei = {}
        if not corpo_sei:
            if (os.getenv("AMBIENTE") or "").strip().upper() == "PROD":
                raise ConnectionError("Não foi possível buscar os detalhes do requerimento em questão - 03.")
            logging.warning(
                "Consulta do processo %s no SEI falhou fora de produção. O detalhe abre sem o link.",
                nro_processo_servidor,
            )

        request_data = corpo_sei.get("data") if isinstance(corpo_sei.get("data"), dict) else {}
        data["link_acesso_sei_nro_processo"] = request_data.get("LinkAcesso") or ""
        data["nro_processo"] = nro_processo_servidor
        data["dt_inicio_gozo"] = _gozo_para_campo(data.get("dt_inicio_gozo"))

    except Exception as e:
        logging.error("Service error: read_analise_sgdp_detalhes_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Detalhes do requerimento em questão buscados com sucesso!", "data": data}


def analise_sgdp_editar_detalhes_service(detalhes_requerimento_data: dict) -> dict:
    try:
        detalhes_requerimento_data["dt_inicio_gozo"] = datetime.strftime(detalhes_requerimento_data["dt_inicio_gozo"], "%Y-%m-%d")
        for ui, _ in enumerate(detalhes_requerimento_data["quinquenios"]):
            detalhes_requerimento_data["quinquenios"][ui]["inicio"] = datetime.strftime(detalhes_requerimento_data["quinquenios"][ui]["inicio"], "%Y-%m-%d")
            detalhes_requerimento_data["quinquenios"][ui]["fim"] = datetime.strftime(detalhes_requerimento_data["quinquenios"][ui]["fim"], "%Y-%m-%d")
            detalhes_requerimento_data["quinquenios"][ui]["ordem_quinquenio"] = 0 if detalhes_requerimento_data["quinquenios"][ui]["ordem_quinquenio"].strip() == "-" else int(detalhes_requerimento_data["quinquenios"][ui]["ordem_quinquenio"])

        nro_documento_concessorio = int(detalhes_requerimento_data.get("evento_despacho_concessorio"))
        bloco_assinatura = int(detalhes_requerimento_data.get("blocos_assinaturas", 0))
        id_requerimento = int(detalhes_requerimento_data.get("id_requerimento", None))
        usuario_id = int(session["usuario"]["id"])
        datetime_now = datetime.now()

        response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/analise_sgdp_detalhes",
                                        json={
                                            "request_data": detalhes_requerimento_data
                                        },
                                        timeout=300)
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível editar os detalhes do requerimento em questão.")
        data = response.get("data")

        response = requisicao_consultar_documento(idUnidade=UNIDADE_SUPLIC, protocoloDocumento=detalhes_requerimento_data.get("evento_despacho_concessorio"), sinRetornarAndamentoGeracao="N", sinRetornarAssinaturas="N", sinRetornarPublicacao="N", sinRetornarCampos="N", sinRetornarBlocos="S")
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar os blocos de assinatura em que Despacho concessório está aberto.")
        blocos_assinaturas = response.get("data").get("Blocos")
        nro_processo = int(response.get("data").get("ProcedimentoFormatado"))

        if bloco_assinatura in [bloco[0] for bloco in BLOCOS_ASSINATURAS] and bloco_assinatura != 0:
            bloco_despacho_concessorio_gerente_secretaria = {
                "bloco_assinatura": bloco_assinatura,
                "usuario_id": usuario_id,
                "dt_inclusao": str(datetime_now)
            }
            response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo, bloco_despacho_concessorio_gerente_secretaria=bloco_despacho_concessorio_gerente_secretaria)
            if response.get("status") != "success":
                raise ConnectionError("Não foi possível atualizar o JSON do requerimento solicitado com os dados do bloco de assinaturas.")
        elif bloco_assinatura in [bloco[0] for bloco in BLOCOS_ORIGEM] and bloco_assinatura != 0:
            bloco_despacho_concessorio_superintendente = {
                "bloco_assinatura": bloco_assinatura,
                "usuario_id": usuario_id,
                "dt_inclusao": str(datetime_now)
            }
            response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo, bloco_despacho_concessorio_superintendente=bloco_despacho_concessorio_superintendente)
            if response.get("status") != "success":
                raise ConnectionError("Não foi possível atualizar o JSON do requerimento solicitado com os dados do bloco de assinaturas.")

    except Exception as e:
        logging.error("Service error: analise_sgdp_editar_detalhes_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        try:
            if bloco_assinatura != 0:
                # Retira dos blocos de assinaturas que está incluído
                for bloco in blocos_assinaturas:
                    response = requisicao_retirar_documento_bloco(idUnidade=UNIDADE_SUPLIC, idBloco=bloco.get("IdBloco"), protocoloDocumento=nro_documento_concessorio)
                    response = response.json()
                    if response.get("status") != "success":
                        logging.error("Não foi possível retirar o documento do bloco requisitado. Documento requisitado: %s", nro_documento_concessorio)
                        raise ConnectionError("Não foi possível retirar o documento do bloco requisitado.")
                else:
                    # Incluí no bloco de assinatura selecionado
                    response = requisicao_incluir_documento_bloco(idUnidade=UNIDADE_SUPLIC, idBloco=bloco_assinatura, protocoloDocumento=nro_documento_concessorio, anotacao="Documento inserido no SEI via Portal-SGDP.")
                    response = response.json()
                    if response.get("status") != "success":
                        raise ConnectionError("Não foi possível incluir o Despacho concessório ao bloco de assinaturas requisitado.")

        except Exception as e:
            logging.error("Service error: analise_sgdp_editar_detalhes_service. Erro: %s", e)
            return {"status": "error", "message": f"{str(e)}", "data": ""}
        else:
            return {"status": "success", "message": "Detalhes do requerimento em questão editados e Despacho concessório incluído ao bloco de assinaturas com sucesso!", "data": data}


def lista_filtros_requerimentos_lp_service() -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/lista_filtros_requerimentos_lp",
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a busca dos filtros de requerimentos da página.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: lista_filtros_requerimentos_lp_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Lista de filtros buscada com sucesso!", "data": data}


def encaminhar_docs_blocos_service(encaminhar_docs_bloco_data: dict) -> dict:
    try:
        bloco_origem = int(encaminhar_docs_bloco_data.get("bloco_origem"))
        bloco_destino = int(encaminhar_docs_bloco_data.get("bloco_destino"))
        anotacao = encaminhar_docs_bloco_data.get("anotacao")
        usuario_id = int(session.get("usuario").get("id"))

        transferir_bloco_gen = docs_assinados_bloco01_encaminhar_bloco02(unidade_origem=UNIDADE_SUPLIC, unidade_destino=UNIDADE_SUPLIC, bloco_origem=bloco_origem, bloco_destino=bloco_destino, anotacao=anotacao, generator=True)

        continuar = True
        while continuar:
            documento_formatado = next(transferir_bloco_gen, None)

            datetime_now = datetime.now()
            if documento_formatado is None:
                continuar = False
            else:
                tentativa = 0
                consultar_documento = False
                consultar_requerimento = False
                atualizar_json = False
                while tentativa <= 5:
                    try:
                        if not consultar_documento:
                            response = requisicao_consultar_documento(idUnidade=UNIDADE_SUPLIC, protocoloDocumento=documento_formatado)
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError(f"Não foi possível consultar os detalhes do requerimento do documento em questão; Documento: {documento_formatado}")
                            data = response.get("data")
                            nro_processo = int(data.get("ProcedimentoFormatado"))
                            consultar_documento = True

                        if not consultar_requerimento:
                            response = read_requerimento_byProcesso_service(processo=nro_processo)
                            if response.get("status") != "success":
                                logging.error(f"Service error: checar_assinaturas_bloco_service. Erro: Não foi possível consultar os dados do requerimento pelo nro. do processo do documento; Documento: \"{documento_formatado}\".")
                                raise ConnectionError(f"Não foi possível consultar os dados do requerimento pelo nro. do processo do documento; Documento: \"{nro_processo}\".")
                            data = response.get("data")
                            if len(data) > 1:
                                for ui, requerimento in enumerate(data):
                                    requerimento_concessorio = requerimento.get("eventos_json").get("evento_despacho_concessorio")
                                    if requerimento_concessorio:
                                        if int(requerimento_concessorio) == int(nro_processo):
                                            data = data[ui]
                                            break
                                else:
                                    raise ValueError(f"Não foi possível encontrar o processo de requerimento do documento requisitado; Documento: \"{documento_formatado}\".")
                            else:
                                data = data[0]
                            consultar_requerimento = True

                        if not atualizar_json:
                            id_requerimento = int(data.get("id"))
                            bloco_despacho_concessorio_gerente_secretaria = {
                                "bloco_assinatura": bloco_destino,
                                "usuario_id": usuario_id,
                                "dt_inclusao": str(datetime_now)
                            }
                            response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo, bloco_despacho_concessorio_gerente_secretaria=bloco_despacho_concessorio_gerente_secretaria)
                            if response.get("status") != "success":
                                raise ConnectionError(f"Não foi possível atualizar os eventos do requerimento com os dados de inclusão ao bloco de assinaturas; Documento: {documento_formatado}; Processo: {nro_processo}.")
                            atualizar_json = True

                    except Exception as e:
                        logging.error(f"Service error: encaminhar_docs_blocos_service. Tentativa: {tentativa}. Erro: %s", e)
                        tentativa = tentativa + 1
                        if tentativa > 5:
                            raise
                        time.sleep(1)
                    tentativa = 6
                next(transferir_bloco_gen)

    except Exception as e:
        logging.error("Service error: lista_filtros_requerimentos_lp_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        tentativa = 1
        unidade = ""
        gabinete = False
        gevan = False
        while tentativa <= 5:
            try:
                if not gabinete:
                    response = requisicao_disponibilizar_bloco(idUnidade=UNIDADE_GABINETE, idBloco=bloco_destino)
                    response = response.json()
                    if response.get("status") != "success":
                        logging.error(f"Não foi possível disponibilizar o bloco \"{bloco_destino}\" na unidade \"{UNIDADE_GABINETE}\".")
                        unidade = UNIDADE_GABINETE
                        raise ConnectionError(f"Não foi possível disponibilizar o bloco \"{bloco_destino}\" na unidade \"{UNIDADE_GABINETE}\".")
                    else:
                        gabinete = True

                if not gevan:
                    response = requisicao_disponibilizar_bloco(idUnidade=UNIDADE_GEVAN, idBloco=bloco_destino)
                    response = response.json()
                    if response.get("status") != "success":
                        logging.error(f"Não foi possível disponibilizar o bloco \"{bloco_destino}\" na unidade \"{UNIDADE_GEVAN}\".")
                        unidade = UNIDADE_GEVAN
                        raise ConnectionError(f"Não foi possível disponibilizar o bloco \"{bloco_destino}\" na unidade \"{UNIDADE_GEVAN}\".")
                    else:
                        gevan = True
                tentativa = 6

            except Exception as e:
                logging.error(f"Não foi possível disponibilizar o bloco na unidade(s) requisitada. Tentativa: {tentativa}; unidade: {unidade}.")
                tentativa = tentativa + 1
                if tentativa > 5:
                    return {"status": "error", "message": f"{str(e)}", "data": ""}
                time.sleep(1)
        else:
            return {"status": "success", "message": "Ação completada com sucesso!", "data": ""}


def retornar_ficha_analise_service(id_requerimento: int, nro_processo: int, status_requerimento: int = 5) -> dict:
    try:
        id_requerimento = int(id_requerimento)
        nro_processo = int(nro_processo)
        status_requerimento = int(status_requerimento)

        # Limpa o evento do Despacho concessório
        # response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo, evento_despacho_concessorio="")
        # if response.get("status") != "success":
            # raise ConnectionError("Não foi possível limpar o JSON do Despacho concessório.")

    except Exception as e:
        logging.error("Service error: retornar_ficha_analise_service-01. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        try:
            response = update_status_requerimento_service(id_requerimento=id_requerimento, nro_processo=nro_processo, status_requerimento=status_requerimento)
            if response.get("status") != "success":
                return {"status": "success", "message": "Não foi possível retornar o requerimento para análise da ficha."}

        except Exception as e:
            logging.error("Service error: retornar_ficha_analise_service-02. Erro: %s", e)
            return {"status": "error", "message": f"{str(e)}", "data": ""}
        else:
            return {"status": "success", "message": "Ação completada com sucesso!", "data": ""}


def listar_blocos_assinaturas_service():
    try: 
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/blocos_assinatura_despacho",
                                        json={
                                            "todos_blocos": True
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a busca dos filtros de requerimentos da página.")
        lista_blocos_assinaturas = response.get("opcoes")

        blocos_origem = [item[0] for item in BLOCOS_ORIGEM]
        blocos_destino = [item[0] for item in BLOCOS_ASSINATURAS]
        lista_blocos_assinaturas = {
            "blocos_origem": [item for item in lista_blocos_assinaturas if int(item.get("id")) in blocos_origem],
            "blocos_destino": [item for item in lista_blocos_assinaturas if int(item.get("id")) in blocos_destino]
        }
        for ui, _ in enumerate(lista_blocos_assinaturas["blocos_origem"]):
            lista_blocos_assinaturas["blocos_origem"][ui]["rotulo_opcao"] = lista_blocos_assinaturas["blocos_origem"][ui]["rotulo_opcao"].replace("Bloco Licença-Prêmio ", "").replace(" assinar p/ SUPLIC", "")
        for ui, _ in enumerate(lista_blocos_assinaturas["blocos_destino"]):
            lista_blocos_assinaturas["blocos_destino"][ui]["rotulo_opcao"] = lista_blocos_assinaturas["blocos_destino"][ui]["rotulo_opcao"].replace("Bloco Licença-Prêmio ", "").replace(" assinar p/ SUPLIC", "")

    except Exception as e:
        logging.error("Service error: listar_blocos_assinaturas_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Ação completada com sucesso!", "data": lista_blocos_assinaturas}


def checar_assinaturas_bloco_service(bloco_assinatura: int):
    try:
        bloco_assinatura = int(bloco_assinatura)

        response = requisicao_consultar_bloco(idUnidade=UNIDADE_SUPLIC, idBloco=bloco_assinatura, sinRetornarProtocolos="S")
        response = response.json()
        protocolocos = response.get("data").get("Protocolos")

        for documento in protocolocos:
            lista_ausentes = set()
            lista_assinaturas = [assinatura.get("CargoFuncao") for assinatura in documento.get("Assinaturas")]
            gerente = True if "Gerente" in lista_assinaturas else False
            superintendente = True if "Superintendente" in lista_assinaturas else False
            secretaria = True if "Secretário(a) de Estado" in lista_assinaturas else False

            if not gerente: lista_ausentes.add("Gerente")
            if not superintendente: lista_ausentes.add("Superintendente")
            if not secretaria: lista_ausentes.add("Secretário(a) de Estado")
            
            if lista_ausentes:
                ausente = ", ".join(lista_ausentes)
                return {"status": "erro", "message": f"Pelo menos um documento presente no bloco encontra-se sem uma das assinaturas; Documento: \"{documento.get("ProtocoloFormatado")}\" Assinatura ausente: \"{ausente}\"", "data": ""}
        else:
            return {"status": "success", "message": "Todos os documentos presente no bloco encontram-se com as devidas assinaturas!", "data": ""}
    except Exception as e:
        logging.error("Service error: checar_assinaturas_bloco_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}


def tramitar_documentos_bloco_service(bloco_assinatura: int):
    try:
        bloco_assinatura = int(bloco_assinatura)

        response = checar_assinaturas_bloco_service(bloco_assinatura=bloco_assinatura)
        if response.get("status") != "success":
            return response

        response = requisicao_consultar_bloco(idUnidade=UNIDADE_SUPLIC, idBloco=bloco_assinatura, sinRetornarProtocolos="S")
        response = response.json()
        protocolocos = response.get("data").get("Protocolos")

        for documento in protocolocos:
            try:
                nro_documento = documento.get("ProtocoloFormatado")
                dados_documento = requisicao_consultar_documento(idUnidade=UNIDADE_SUPLIC, protocoloDocumento=nro_documento)
                dados_processo = dados_documento.json()
                processo = int(dados_processo["data"]["ProcedimentoFormatado"])

                response = read_requerimento_byProcesso_service(processo=processo)
                if response.get("status") != "success":
                    logging.error(f"Service error: checar_assinaturas_bloco_service. Erro: Não foi possível consultar os dados do requerimento pelo nro. do processo do documento; Documento: \"{processo}\".")
                    raise ConnectionError(f"Não foi possível consultar os dados do requerimento pelo nro. do processo do documento; Documento: \"{processo}\".")
                data = response.get("data")

                if len(data) > 1:
                    for ui, requerimento in enumerate(data):
                        requerimento_concessorio = requerimento.get("eventos_json").get("evento_despacho_concessorio")
                        if requerimento_concessorio:
                            if int(requerimento_concessorio) == int(nro_documento):
                                processo_data = data[ui]
                                break
                    else:
                        raise ValueError(f"Não foi possível encontrar o processo de requerimento do documento requisitado; Documento: \"{nro_documento}\".")
                else:
                    processo_data = data[0]

                if not processo_data.get("eventos_json").get("rhnet"):
                    response = update_eventos_json_processos_service(id_requerimento=processo_data.get("id"), nro_processo=processo_data.get("processo"), rhnet={"lancado_em": None, "resposta_lancamento": None, "resultado": None, "usuario": None, "prints": []})
                    if response.get("status") != "success":
                        raise ConnectionError(f"Não foi possível atualizar o JSON de \"rhnet\" do requerimento em questão; Documento: \"{processo}\".")

                if not processo_data.get("eventos_json").get("conclusivo"):
                    response = update_eventos_json_processos_service(id_requerimento=processo_data.get("id"), nro_processo=processo_data.get("processo"), conclusivo={"gerado_em": None, "evento": None, "resposta_lancamento": None, "resultado": None, "usuario": None, "link": None, "bloco": None, "assinatura": {}})
                    if response.get("status") != "success":
                        raise ConnectionError(f"Não foi possível atualizar o JSON de \"conclusivo\" do requerimento em questão; Documento: \"{processo}\".")

            except Exception as e:
                logging.error("Service error: tramitar_documentos_bloco_service. Erro: %s", e)
                return {"status": "error", "message": f"{str(e)}", "data": ""}
            else:
                try:
                    tentativa = 1
                    retirar_bloco = False
                    disponibilizar_gefop = False
                    while tentativa <= 5:
                        try:
                            if not retirar_bloco:
                                response = requisicao_retirar_documento_bloco(idUnidade=UNIDADE_SUPLIC, idBloco=bloco_assinatura, protocoloDocumento=nro_documento)
                                response = response.json()
                                if response.get("status") != "success":
                                    raise ConnectionError(f"Não foi possível retirar o documento do bloco de assinatura; Bloco de assinatura: \"{bloco_assinatura}\"; Documento: \"{processo}\".")
                                else:
                                    retirar_bloco = True

                            if not disponibilizar_gefop:
                                response = requisicao_enviar_processo(idUnidade=UNIDADE_SUPLIC, protocoloProcedimento=processo, unidadesDestino=[str(UNIDADE_GEFOP)], SinManterAbertoUnidade="N")
                                response = response.json()
                                if response.get("status") != "success":
                                    raise ConnectionError(f"Não foi possível disponibilizar o documento na GEFOP; Documento: \"{processo}\".")
                                else:
                                    disponibilizar_gefop = True
                            tentativa = 6

                        except Exception as e:
                            logging.error(f"Service error: tramitar_documentos_bloco_service. Tentativa: {tentativa}; Erro: {str(e)}")
                            tentativa = tentativa + 1
                            if tentativa > 5:
                                raise
                            time.sleep(1)

                except Exception as e:
                    logging.error("Service error: tramitar_documentos_bloco_service. Erro: %s", e)
                    return {"status": "error", "message": f"{str(e)}", "data": ""}
                else:
                    tentativa = 0
                    while tentativa <= 5:
                        try:
                            response = update_status_requerimento_service(id_requerimento=processo_data.get("id"), nro_processo=processo, status_requerimento=9)
                            if response.get("status") != "success":
                                raise ConnectionError(f"Não foi possível atualizar o status do requerimento em questão; Documento: \"{processo}\".")
                            tentativa = 6

                        except Exception as e:
                            logging.error(f"Service error: tramitar_documentos_bloco_service. Tentativa: {tentativa}; Erro: {str(e)}")
                            tentativa = tentativa + 1
                            if tentativa > 5:
                                raise
                            time.sleep(1)

    except Exception as e:
        logging.error("Service error: tramitar_documentos_bloco_service. Erro: %s", e)
        return {"status": "error", "message": f"Não foi possível realizar a ação de tramitar os documentos do bloco de assinatura por completo. Erro: {str(e)}.", "data": ""}
    else:
        return {"status": "success", "message": "Todas as ações de tramitar os documentos do bloco de assinatura realizadas com sucesso por completo!", "data": ""}


def read_requerimento_byProcesso_service(processo: str) -> dict:
    try:
        validacao = int(processo)
        del validacao

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/read_requerimento_byProcesso",
                                        params={
                                            "processo": processo
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError(f"Não foi possível realizar a busca de requerimento do documento em questão. Documento: {processo}")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: listar_blocos_assinaturas_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Ação completada com sucesso!", "data": data}


def editar_detalhes_consulta_service(detalhes_requerimento_data):
    try:
        id_requerimento = int(detalhes_requerimento_data.get("id_requerimento", None))
        nro_processo_requerimento = int(detalhes_requerimento_data.get("nro_processo_requerimento", None))
        status_requerimento = int(detalhes_requerimento_data.get("status_requerimento", None))

        qtd_meses_gozo = int(detalhes_requerimento_data.get("qt_meses_gozo"))
        dt_inicio_gozo = str(detalhes_requerimento_data.get("dt_inicio_gozo"))
        analista = int(detalhes_requerimento_data.get("analista_id"))
        response = update_detalhes_consulta_page_service(id_requerimento=id_requerimento, qtd_meses_gozo=qtd_meses_gozo, dt_inicio_gozo=dt_inicio_gozo, analista=analista)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar os detalhes do requerimento.")

        response = update_status_requerimento_service(id_requerimento=id_requerimento, nro_processo=nro_processo_requerimento, status_requerimento=status_requerimento)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar o status do requerimento.")
        
        evento_requerimento_lp = detalhes_requerimento_data.get("evento_requerimento_lp")
        evento_ficha_analise = detalhes_requerimento_data.get("evento_ficha_analise")
        evento_despacho_suplic = detalhes_requerimento_data.get("detalhes_requerimento_data")
        evento_despacho_corset = detalhes_requerimento_data.get("evento_despacho_corset")
        evento_despacho_gemos = detalhes_requerimento_data.get("evento_despacho_gemos")
        evento_despacho_modulacao = detalhes_requerimento_data.get("evento_despacho_modulacao")
        evento_despacho_concessorio = detalhes_requerimento_data.get("evento_despacho_concessorio")
        evento_despacho_indeferido = detalhes_requerimento_data.get("evento_despacho_indeferido")
        response = update_eventos_json_processos_service(id_requerimento=id_requerimento, nro_processo=nro_processo_requerimento, evento_requerimento=evento_requerimento_lp, evento_ficha_analise=evento_ficha_analise, evento_despacho_suplic=evento_despacho_suplic, evento_certidao_corset=evento_despacho_corset, evento_despacho_gemos=evento_despacho_gemos, evento_despacho_concessorio=evento_despacho_concessorio, evento_despacho_indeferido=evento_despacho_indeferido, evento_anexo_gemos=evento_despacho_modulacao)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar o JSON do requerimento solicitado com os dados do bloco de assinaturas.")

    except Exception as e:
        logging.error("Service error: editar_detalhes_consulta_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": f"Dados atualizados com sucesso!", "data": ""}


def read_analista_requerimento_service(id_requerimento: int) -> dict:
    try:
        id_requerimento = int(id_requerimento)

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/read_analista_requerimento",
                                        params={
                                            "id_requerimento": id_requerimento
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a busca do analista do requerimento em questão.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: read_analista_requerimento_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Analista do requerimento buscado com sucesso!", "data": data}


def read_analistas_requerimento_service():
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/read_analistas_requerimento",
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a busca do analista do requerimento em questão.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: read_analistas_requerimento_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Analista do requerimento buscado com sucesso!", "data": data}


def update_detalhes_consulta_page_service(id_requerimento: int, qtd_meses_gozo: int, dt_inicio_gozo: datetime.date, analista: int):
    try:
        qtd_meses_gozo = int(qtd_meses_gozo)
        analista = int(analista)
        id_requerimento = int(id_requerimento)

        response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_licenca_premio/update_detalhes_consulta_page",
                                        json={
                                            "id_requerimento": id_requerimento,
                                            "qtd_meses_gozo": qtd_meses_gozo,
                                            "analista": analista,
                                            "dt_inicio_gozo": dt_inicio_gozo
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a atualização do requerimento em questão.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: update_detalhes_consulta_page_service. Erro: %s", e)
        return {"status": "error", "message": f"{str(e)}", "data": ""}
    else:
        return {"status": "success", "message": "Dados atualizados com sucesso!", "data": data}
