from flask import Blueprint, render_template, session, request, jsonify

from app.services.sistema_de_relatorio_goiasprev.sistema_de_relatorio_goiasprev import (
    buscar_dados_relatorio_goiasprev,
    obter_cre_usuario_logado,
)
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


@sistema_de_relatorio_goiasprev_blueprint.route("/")
@login_requerido()
@acesso_requerido(
    sistema=SISTEMA_NOME,
    descricao_nivel_minimo="Usuário",
)
def menu():
    nivel = get_nivel_acesso_usuario(SISTEMA_NOME)
    is_desenvolvedor = _usuario_eh_desenvolvedor()
    registrar_log(
        session["servidor"]["id"],
        "Acessou o menu do Sistema de Relatório Goiasprev.",
    )
    return render_template(
        "sistema_de_relatorio_goiasprev/menu/menu.html",
        nivel=nivel,
        is_desenvolvedor=is_desenvolvedor,
    )


@sistema_de_relatorio_goiasprev_blueprint.route("/relatorio_goiasprev", methods=["GET"])
@login_requerido()
@acesso_requerido(
    sistema=SISTEMA_NOME,
    descricao_nivel_minimo="Usuário",
)
def relatorio_goiasprev():
    servidor_id = (session.get("servidor") or {}).get("id")
    is_desenvolvedor = _usuario_eh_desenvolvedor()
    cre_usuario = obter_cre_usuario_logado(
        servidor_id=servidor_id,
        session_modulacao=session.get("modulacao"),
    )
    registrar_log(
        servidor_id,
        "Acessou a página de Relatório Goiasprev.",
    )
    return render_template(
        "sistema_de_relatorio_goiasprev/relatorio_goiasprev/relatorio_goiasprev.html",
        is_desenvolvedor=is_desenvolvedor,
        cre_usuario=cre_usuario,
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
        referencia_id = request.args.get("referencia_id")

        dados = buscar_dados_relatorio_goiasprev(
            servidor_id=servidor_id,
            is_desenvolvedor=is_desenvolvedor,
            referencia_id=referencia_id,
            session_modulacao=session.get("modulacao"),
        )
        return jsonify(dados)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@sistema_de_relatorio_goiasprev_blueprint.route("/superintendente_goiasprev", methods=["GET"])
@login_requerido()
@acesso_requerido(
    sistema=SISTEMA_NOME,
    descricao_nivel_minimo="Desenvolvedor",
)
def superintendente_goiasprev():
    servidor_id = (session.get("servidor") or {}).get("id")
    registrar_log(
        servidor_id,
        "Acessou a página de Superintendente Goiasprev.",
    )
    return render_template(
        "sistema_de_relatorio_goiasprev/superintendente_goiasprev/superintendente_goiasprev.html"
    )

    servidor_id = (session.get("servidor") or {}).get("id")
    registrar_log(
        servidor_id,
        "Acessou a página de Superintendente Goiasprev.",
    )
    return render_template(
        "sistema_de_relatorio_goiasprev/superintendente_goiasprev/superintendente_goiasprev.html"
    )