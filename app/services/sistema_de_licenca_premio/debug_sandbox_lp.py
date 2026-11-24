"""BFF do sandbox de debug LP (usuario 124 + processo canario)."""

from __future__ import annotations

import os
from typing import Any, Optional

from flask import session

from app.config.requests import requests_session
from app.services.sistema_de_licenca_premio.utils import SISTEMA_LP, pode_usar_debug_sandbox_lp


def _resposta_negada():
    return {"status": "error", "message": "Acesso negado."}, 403


def _url_debug_sandbox(path: str = "") -> str:
    base = f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/debug_sandbox"
    if not path:
        return base
    return f"{base}/{path}"


def _chamar_api(
    method: str,
    path: str = "",
    json_body: Optional[dict] = None,
    params: Optional[dict] = None,
) -> tuple[dict[str, Any], int]:
    url = _url_debug_sandbox(path)
    kwargs = {"timeout": 30}
    if json_body is not None:
        kwargs["json"] = json_body
    if params:
        kwargs["params"] = params
    response = requests_session.request(method, url, **kwargs)
    try:
        body = response.json() or {}
    except ValueError:
        body = {"status": "error", "message": "Resposta invalida da API."}
    if not isinstance(body, dict):
        body = {"status": "error", "message": "Resposta invalida da API."}
    return body, response.status_code


def _atualizar_sessao_perfil_lp(nivel_acesso: dict[str, Any] | None) -> None:
    if not isinstance(nivel_acesso, dict) or nivel_acesso.get("id") is None:
        return

    session["nivel_acesso_atual"] = nivel_acesso
    acessos = session.get("acessos") or []
    for acesso in acessos:
        sistema = acesso.get("sistema") or {}
        if sistema.get("nome") != SISTEMA_LP:
            continue
        acesso["nivel_acesso"] = nivel_acesso
        acesso["nivel_acesso_id"] = nivel_acesso.get("id")
    session["acessos"] = acessos


def buscar_debug_sandbox_lp_bff(processo=None):
    if not pode_usar_debug_sandbox_lp():
        return _resposta_negada()
    texto = str(processo or "").strip()
    params = {"processo": texto} if texto else None
    return _chamar_api("GET", params=params)


def atualizar_perfil_debug_sandbox_lp_bff(nivel_acesso_id):
    if not pode_usar_debug_sandbox_lp():
        return _resposta_negada()
    body, status_code = _chamar_api("POST", "perfil", {"nivel_acesso_id": nivel_acesso_id})
    if body.get("status") == "success":
        _atualizar_sessao_perfil_lp(body.get("nivel_acesso"))
    return body, status_code


def atualizar_processo_debug_sandbox_lp_bff(status_id=None, eventos_json=None, processo=None):
    if not pode_usar_debug_sandbox_lp():
        return _resposta_negada()
    payload: dict[str, Any] = {}
    if status_id is not None:
        payload["status_id"] = status_id
    if eventos_json is not None:
        payload["eventos_json"] = eventos_json
    texto = str(processo or "").strip()
    if texto:
        payload["processo"] = texto
    return _chamar_api("POST", "processo", payload)
