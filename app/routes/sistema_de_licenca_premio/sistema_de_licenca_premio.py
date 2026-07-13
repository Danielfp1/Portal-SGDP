# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from io import BytesIO

from flask import Blueprint, jsonify, render_template, request, send_file, session, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_afastamentos_lp_calculo_service,
    buscar_dados_do_servidor_service,
    buscar_lp_usufruidas_calculo_service,
    buscar_processos_atribuidos_a_mim_service,
    buscar_quinquenios_calculo_service,
    gerar_ficha_de_analise_pdf_bytes,
    gerar_preview_pdf_local_bytes,
    incluir_afastamento_lp_manual_calculo_service,
    listar_processos_atribuicao_service,
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_licenca_premio_blueprint = Blueprint("sistema_de_licenca_premio", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_licenca_premio_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de licenca_premio.

    - / (GET) - Rota para a página inicial do sistema de licenca_premio.

    Returns:
        render_template: Template HTML da página inicial do sistema de licenca_premio.
    """
    nivel_acesso_id = session.get("nivel_acesso_atual", {}).get("id", 0)
    return render_template(
        "sistema_de_licenca_premio/home/home.html",
        nivel_acesso_id=nivel_acesso_id,
    )


@sistema_de_licenca_premio_blueprint.route("/ficha_de_analise", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def ficha_de_analise_page():
    """Página dedicada à pré-visualização da ficha de análise (PDF mock)."""
    vinculo = (request.args.get("vinculo") or "").strip()
    vinculo_id = (request.args.get("vinculo_id") or "").strip()
    return render_template(
        "sistema_de_licenca_premio/home/pagina_ficha_de_analise.html",
        vinculo=vinculo,
        vinculo_id=vinculo_id,
    )


@sistema_de_licenca_premio_blueprint.route("/calculo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def calculo():
    """Página de cálculo da licença prêmio (busca de vínculos por CPF)."""
    return render_template("sistema_de_licenca_premio/home/calculo.html")


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def atribuir_processo():
    """Listagem de processos SEI para criação de despacho."""
    return render_template(
        "sistema_de_licenca_premio/home/atribuir_processo.html",
        url_listar=url_for("sistema_de_licenca_premio.atribuir_processo_listar"),
    )


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def atribuir_processo_listar():
    """Proxy que encaminha a listagem de processos SEI para a API SGDP."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = listar_processos_atribuicao_service(
            filtro_atribuicao=payload.get("filtro_atribuicao"),
            numero_processo=payload.get("numero_processo"),
        )
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/processos_atribuidos_a_mim", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def processos_atribuidos_a_mim():
    """Listagem de processos SEI atribuídos ao usuário logado."""
    return render_template(
        "sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html",
        url_listar=url_for("sistema_de_licenca_premio.processos_atribuidos_a_mim_listar"),
        url_ficha_analise=url_for("sistema_de_licenca_premio.ficha_de_analise_page"),
    )


@sistema_de_licenca_premio_blueprint.route("/processos_atribuidos_a_mim/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def processos_atribuidos_a_mim_listar():
    """Proxy que encaminha a listagem de processos atribuídos ao usuário para a API SGDP."""
    try:
        resultado = buscar_processos_atribuidos_a_mim_service()
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/preview_pdf_local/arquivo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def preview_pdf_local_arquivo():
    """Devolve o PDF de teste (mock) para uso com ``fetch`` na página de pré-visualização."""
    tamanho = (request.args.get("t") or "m").strip().lower()
    pdf_bytes = gerar_preview_pdf_local_bytes(tamanho)
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="preview_ficha_de_analise.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="preview_ficha_de_analise.pdf"'
    return response


@sistema_de_licenca_premio_blueprint.route("/buscar_dados_do_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_dados_do_servidor():
    """Encaminha a chamada para a API SGDP (BFF) e retorna os dados do servidor pelo vinculo_id."""
    payload = request.get_json(silent=True) or {}
    vinculo_id = payload.get("vinculo_id")

    try:
        return jsonify(buscar_dados_do_servidor_service(vinculo_id)), 200
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/buscar_quinquenios", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_quinquenios():
    """Proxy: quinquênios do vínculo para a página de cálculo."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_quinquenios_calculo_service(payload.get("vinculo_id"))
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/buscar_lp_usufruidas", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_lp_usufruidas():
    """Proxy: LP usufruídas do vínculo para a página de cálculo."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_lp_usufruidas_calculo_service(payload.get("vinculo_id"))
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/buscar_afastamentos_lp_novo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_afastamentos_lp_novo():
    """Proxy: afastamentos LP do vínculo para a página de cálculo."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_afastamentos_lp_calculo_service(payload.get("vinculo_id"))
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/incluir_afastamento_lp_manual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def incluir_afastamento_lp_manual():
    """Proxy: inclusão manual de Licença-Prêmio em Afastamentos LP."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = incluir_afastamento_lp_manual_calculo_service(
            payload.get("vinculo_id"),
            payload.get("data_de_inicio"),
            payload.get("data_de_termino"),
        )
        status_code = resultado.pop("http_status", None)
        if status_code is None:
            status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/emitir_ficha_de_analise", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def emitir_ficha_de_analise():
    """Gera o PDF da ficha de análise consultando os afastamentos via API."""
    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()

    try:
        pdf_bytes = gerar_ficha_de_analise_pdf_bytes(payload, vinculo_id)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="ficha_de_analise.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="ficha_de_analise.pdf"'
    return response