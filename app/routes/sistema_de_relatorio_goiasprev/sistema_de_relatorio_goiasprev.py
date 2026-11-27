import os
from flask import Blueprint, render_template, session, request, jsonify

from app.config.requests import requests_session
from app.utils.acessos_utils import (
    acesso_requerido,
    atualizar_sistema,
    get_nivel_acesso_usuario,
    login_requerido,
)
from app.utils.log_utils import registrar_log

sistema_de_relatorio_goiasprev_blueprint = Blueprint(
    "sistema_de_relatorio_goiasprev", __name__
)

SISTEMA_NOME = "Sistema de Relatório Goiasprev"


def _usuario_eh_desenvolvedor() -> bool:
    nivel_atual = session.get("nivel_acesso_atual") or {}
    if isinstance(nivel_atual, dict):
        descricao = str(nivel_atual.get("descricao") or "").strip().lower()
        if descricao == "desenvolvedor":
            return True
        try:
            if int(nivel_atual.get("nivel") or 0) >= 10:
                return True
        except (ValueError, TypeError):
            pass

    for acesso in session.get("acessos") or []:
        sistema = (acesso.get("sistema") or {}).get("nome")
        if sistema == SISTEMA_NOME:
            nivel_obj = acesso.get("nivel_acesso") or {}
            desc = str(nivel_obj.get("descricao") or "").strip().lower()
            if desc == "desenvolvedor":
                return True
            try:
                if int(nivel_obj.get("nivel") or 0) >= 10:
                    return True
            except (ValueError, TypeError):
                pass

    try:
        return int(get_nivel_acesso_usuario(SISTEMA_NOME) or 0) >= 10
    except (ValueError, TypeError):
        return False


@sistema_de_relatorio_goiasprev_blueprint.before_request
def atualizar_sistema_antes_da_requisicao():
    atualizar_sistema()


@sistema_de_relatorio_goiasprev_blueprint.route("/", methods=["GET"])
@sistema_de_relatorio_goiasprev_blueprint.route("/relatorio_goiasprev", methods=["GET"])
@login_requerido()
@acesso_requerido(
    sistema=SISTEMA_NOME,
    descricao_nivel_minimo="Usuário",
)
def relatorio_goiasprev():
    servidor_id = (session.get("servidor") or {}).get("id")
    is_desenvolvedor = _usuario_eh_desenvolvedor()

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_relatorio_goiasprev_api/api_obter_cre_usuario_logado",
            json={
                "servidor_id": servidor_id,
                "session_modulacao": session.get("modulacao"),
            },
        )
        cre_usuario = response.json() if response.status_code == 200 else {"cre_id": None, "cre_nome": None}
    except Exception:
        cre_usuario = {"cre_id": None, "cre_nome": None}

    registrar_log(
        "info",
        "Acessou a página de Relatório Goiasprev.",
    )
    return render_template(
        "sistema_de_relatorio_goiasprev/relatorio_goiasprev/relatorio_goiasprev.html",
        is_desenvolvedor=is_desenvolvedor,
        cre_usuario=cre_usuario,
        hide_btn_voltar=True,
    )


@sistema_de_relatorio_goiasprev_blueprint.route("/relatorio_goiasprev/dados", methods=["GET"])
@login_requerido()
@acesso_requerido(
    sistema=SISTEMA_NOME,
    descricao_nivel_minimo="Usuário",
)
def dados_relatorio_goiasprev():
    try:
        servidor_id = (session.get("servidor") or {}).get("id")
        is_desenvolvedor = _usuario_eh_desenvolvedor()
        modo = request.args.get("modo", "cre")

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_relatorio_goiasprev_api/api_buscar_dados_relatorio_goiasprev",
            json={
                "servidor_id": servidor_id,
                "is_desenvolvedor": is_desenvolvedor,
                "modo": modo,
            },
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500