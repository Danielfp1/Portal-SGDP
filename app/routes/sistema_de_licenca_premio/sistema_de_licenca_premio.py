# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from io import BytesIO

from flask import Blueprint, flash, jsonify, render_template, request, send_file, session, url_for, Response
from markupsafe import Markup

from datetime import datetime

import os
import json
import re
from werkzeug.utils import secure_filename
# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_licenca_premio.despacho_suplic import (
    MontagemDespachoSuplicError,
    montar_conteudo_secoes_despacho_suplic,
)
from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_afastamentos_lp_calculo_service,
    buscar_dados_do_servidor_service,
    buscar_lp_usufruidas_calculo_service,
    buscar_processos_atribuidos_a_mim_service,
    get_link_processo_lp_service,
    validar_evento_documento_lp_service,
    verificar_encaminhar_processo_lp_service,
    salvar_dados_despacho_lp_service,
    sync_processos_sei_lp_service,
    buscar_quinquenios_calculo_service,
    gerar_ficha_de_analise_pdf_bytes,
    gerar_preview_pdf_local_bytes,
    incluir_afastamento_lp_manual_calculo_service,
    listar_processos_atribuicao_service,
    atribuir_processo_lp_portal_service,
    buscar_dados_ranking_service,
    verificar_servidor_gevan_service,
    cadastrar_ocorrencia_manual_gevan_service,
    enviar_servidor_gefop_service,
    get_ocorrencias_manuais_vinculo_service,
    buscar_pdf_service,
    concluir_gefop_service,
    gerenciar_lock,
    get_ocorrencias_validadas_vinculo_service,
    validar_ocorrencia_vinculo_service,
    editar_ocorrencia_manual_gevan_service,
    marcar_sem_ocorrencias_service
)
from app.services.sistema_de_licenca_premio.cadastrar_ocorrencia_lp_rhnet import cadastrar_ocorrencia_lp_rhnet_service

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_licenca_premio_blueprint = Blueprint("sistema_de_licenca_premio", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################


def _mensagem_flash_com_link(texto: str, link: str | None) -> Markup | str:
    """Monta mensagem flash com link clicável para documento no SEI."""
    link_limpo = (link or "").strip()
    if not link_limpo:
        return texto
    return Markup(
        f'{texto} <a href="{link_limpo}" target="_blank" rel="noopener noreferrer">'
        f"Abrir documento no SEI</a>."
    )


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
    return render_template("sistema_de_licenca_premio/home/calculo.html",
        hide_btn_voltar=True                       
    )


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def atribuir_processo():
    """Listagem de processos SEI para criação de despacho."""
    return render_template(
        "sistema_de_licenca_premio/home/atribuir_processo.html",
        url_listar=url_for("sistema_de_licenca_premio.atribuir_processo_listar"),
        url_sync=url_for("sistema_de_licenca_premio.sync_processos_sei"),
        url_atribuir=url_for("sistema_de_licenca_premio.atribuir_processo_atribuir"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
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


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo/atribuir", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def atribuir_processo_atribuir():
    """Proxy: atribui processo no SEI e persiste em SGDP_SISTEMA_LP_PROCESSOS."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = atribuir_processo_lp_portal_service(
            processo=payload.get("processo"),
            analista_id=payload.get("analista_id"),
        )
        status_code = resultado.pop("http_status", None)
        if status_code is None:
            status_code = 200 if resultado.get("status") == "success" else 500

        mensagem = resultado.get("message") or "Processo atribuído com sucesso."
        if resultado.get("status") == "success":
            flash(mensagem, "success")
            return jsonify({**resultado, "reload": True}), status_code

        flash(mensagem, "error")
        return jsonify({**resultado, "reload": True}), status_code
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


@sistema_de_licenca_premio_blueprint.route("/processos_atribuidos_a_mim", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def processos_atribuidos_a_mim():
    """Listagem de processos LP atribuídos ao usuário logado."""
    return render_template(
        "sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html",
        url_listar=url_for("sistema_de_licenca_premio.processos_atribuidos_a_mim_listar"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_salvar_despacho=url_for("sistema_de_licenca_premio.salvar_dados_despacho"),
        url_validar_evento_documento=url_for("sistema_de_licenca_premio.validar_evento_documento"),
        url_verificar_encaminhar=url_for("sistema_de_licenca_premio.verificar_encaminhar_processo"),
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


@sistema_de_licenca_premio_blueprint.route("/salvar_dados_despacho", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def salvar_dados_despacho():
    """Proxy BFF: monta HTML, grava dados do modal e inclui despacho no SEI. Flash + reload só no sucesso."""
    dados = request.get_json(silent=True) or {}
    vinculo_id = dados.get("vinculo_id")
    if vinculo_id in (None, "", 0):
        return jsonify({
            "status": "error",
            "message": "Selecione um vínculo.",
        }), 400

    evento_requerimento = (dados.get("evento_requerimento") or "").strip()
    evento_cre = (dados.get("evento_cre") or "").strip()
    if (
        evento_requerimento
        and evento_cre
        and re.sub(r"\D", "", evento_requerimento) == re.sub(r"\D", "", evento_cre)
    ):
        return jsonify({
            "status": "error",
            "message": "Requerimento e CRE não podem ser o mesmo número de documento.",
        }), 400

    try:
        nome_analista = (session.get("servidor") or {}).get("nome")
        dados["conteudo_secoes"] = montar_conteudo_secoes_despacho_suplic(
            vinculo_id,
            nome_analista=nome_analista,
        )
    except MontagemDespachoSuplicError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except (ValueError, RuntimeError) as error:
        mensagem = str(error) or "Erro ao buscar dados do servidor para montar o despacho."
        return jsonify({"status": "error", "message": mensagem}), 400

    try:
        resultado = salvar_dados_despacho_lp_service(dados)
        if resultado.get("status") == "success":
            mensagem_base = resultado.get("message") or "Despacho gerado e incluído no SEI com sucesso."
            flash(
                _mensagem_flash_com_link(mensagem_base, resultado.get("link_documento")),
                "success",
            )
            return jsonify({"status": "success", "message": mensagem_base, "reload": True})

        mensagem = resultado.get("message") or "Erro ao gerar o despacho."
        http_status = resultado.get("http_status") or 400
        return jsonify({"status": "error", "message": mensagem}), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao gerar o despacho.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/validar_evento_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def validar_evento_documento():
    """Proxy BFF: valida evento SEI no processo (feedback inline no modal, sem flash)."""
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    evento = (dados.get("evento") or "").strip()
    evento_referencia = (dados.get("evento_referencia") or "").strip()

    try:
        resultado = validar_evento_documento_lp_service(
            processo,
            evento,
            evento_referencia or None,
        )
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception:
        return jsonify({
            "status": "error",
            "valido": False,
            "message": "Erro ao validar número do documento no SEI.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/verificar_encaminhar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def verificar_encaminhar_processo():
    """Proxy BFF: verifica assinatura do despacho SUPLIC antes do encaminhamento. Flash + reload."""
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    if not processo:
        mensagem = "Número do processo não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400

    try:
        resultado = verificar_encaminhar_processo_lp_service(processo)
        if resultado.get("status") != "success":
            mensagem = resultado.get("message") or "Erro ao verificar encaminhamento."
            flash(mensagem, "error")
            http_status = resultado.get("http_status") or 400
            return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status

        link = resultado.get("link") or ""
        if resultado.get("encaminhado"):
            mensagem = "Processo encaminhado para a SGDP com sucesso."
            flash(mensagem, "success")
            return jsonify({"status": "success", "message": mensagem, "reload": True})

        if resultado.get("assinado"):
            mensagem = "Despacho SUPLIC assinado, mas o processo não foi encaminhado."
            flash(mensagem, "warning")
            return jsonify({"status": "success", "message": mensagem, "reload": True})

        mensagem_base = "O despacho SUPLIC ainda não está assinado."
        flash(_mensagem_flash_com_link(mensagem_base, link), "warning")
        return jsonify({"status": "success", "message": mensagem_base, "reload": True})
    except Exception:
        mensagem = "Erro ao verificar encaminhamento do processo."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


@sistema_de_licenca_premio_blueprint.route("/get_link_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Desenvolvedor")
def get_link_processo():
    """Proxy BFF: obtém LinkAcesso do processo via API SGDP (LP). Em erro, grava flash."""
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    if not processo:
        mensagem = "Número do processo não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400

    try:
        resultado = get_link_processo_lp_service(processo)
        if resultado.get("status") == "success" and resultado.get("link"):
            return jsonify({"status": "success", "link": resultado["link"]})

        mensagem = resultado.get("message") or "Link do processo não encontrado."
        flash(mensagem, "error")
        http_status = resultado.get("http_status") or 404
        return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status
    except Exception:
        mensagem = "Erro ao recuperar o link do processo."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


@sistema_de_licenca_premio_blueprint.route("/sync_processos_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def sync_processos_sei():
    """Proxy que dispara sync read-only de processos SEI da unidade LP."""
    try:
        resultado = sync_processos_sei_lp_service()
        status_code = 200 if resultado.get("status") == "success" else 500
        mensagem = resultado.get("message") or "Sync concluído."

        if resultado.get("status") == "success":
            flash(mensagem, "success")
            return jsonify({**resultado, "reload": True}), status_code

        flash(mensagem, "error")
        return jsonify({**resultado, "reload": True}), status_code
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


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

# Página GEVAN
@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_gevan", methods=["GET"])
@login_requerido()
def cadastrar_ocorrencia_gevan():
    # 1. Captura parâmetros da URL
    query = request.args.get("query", default=None, type=str)
    cre_id = request.args.get("cre_id", default=None, type=str)
    cargo = request.args.get("cargo", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    page_size = 10 
    sort = request.args.get("sort", default="posicao_rank", type=str)
    order = request.args.get("order", default="asc", type=str)

    status_lock = request.args.get("status_lock", default="todos")
    usuario_id_logado = session.get("usuario", {}).get("id")
    
    # CORREÇÃO: A chave foi alterada de "termo_busca" para "termo"
    payload = { 
        "termo": query, 
        "apenas_verificados": False, 
        "sort_column": sort, 
        "sort_order": order, 
        "cre_id": cre_id, 
        "usuario_id_logado": usuario_id_logado, 
        "status_lock": status_lock 
    }
    
    # 2. Busca todos os dados via API
    resultado = buscar_dados_ranking_service(payload)
    dados_completos = resultado.get("data", []) if resultado.get("status") == "success" else []
    lista_cres = resultado.get("cres", [])
    lista_cargos = sorted({str(row.get("cargo", "")).strip() for row in (resultado.get("data", []) or []) if row.get("cargo")})

    if cargo:
        cargo_lower = cargo.strip().lower()
        dados_completos = [row for row in dados_completos if str(row.get("cargo", "")).strip().lower() == cargo_lower]

    # 3. Lógica de Paginação Manual (Slicing)
    total = len(dados_completos)
    paginas = max(1, (total + page_size - 1) // page_size)
    
    if page > paginas:
        page = paginas
    if page < 1:
        page = 1
        
    offset = (page - 1) * page_size
    dados_paginados = dados_completos[offset:offset + page_size]

    return render_template(
        "sistema_de_licenca_premio/cadastrar_ocorrencia_gevan/cadastrar_ocorrencia_gevan.html",
        hide_btn_voltar=True,
        dados=dados_paginados,
        total=total,
        paginas=paginas,
        pagina_atual=page,
        query=query,
        cres=lista_cres,
        cargos=lista_cargos,
        selected_cre=cre_id,
        selected_cargo=cargo,
        sort_column=sort,
        sort_order=order,
        usuario_id_logado=usuario_id_logado,
        status_lock=status_lock
    )

# @sistema_de_licenca_premio_blueprint.route("get_ocorrencias_vinculo", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
# def portal_get_ocorrencias_vinculo():
#     try:
#         data = request.get_json()
        
#         # Chama a API
#         response = get_ocorrencias_vinculo_service(data)
#         try:
#             return jsonify(response.json()), response.status_code
#         except:
#             return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
#     except Exception as e:
#         return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/verificar_servidor_gevan", methods=["POST"])
@login_requerido()
def verificar_servidor_gevan():
    try:
        data = request.get_json()
        
        # Chama a API
        response = verificar_servidor_gevan_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Repositório dos pdfs temporários
BASE_PATH_PDFS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdfs_gevan"

@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_manual_gevan", methods=["POST"])
@login_requerido()
def cadastrar_ocorrencia_manual_gevan():
    try:
        vinculo_id = request.form.get("vinculo_id")
        ocorrencias_json = request.form.get("ocorrencias")
        usuario_id = session.get("usuario", {}).get("id")

        if not vinculo_id or not ocorrencias_json:
            return jsonify({"status": "error", "message": "Dados incompletos"}), 400

        ocorrencias = json.loads(ocorrencias_json)
        
        pasta_vinculo = os.path.join(BASE_PATH_PDFS, str(vinculo_id))
        if not os.path.exists(pasta_vinculo):
            os.makedirs(pasta_vinculo)

        # O LOOP DEVE ENVOLVER TODA A LÓGICA DE ARQUIVO
        for oc in ocorrencias:
            idx = oc.get('temp_index') # Aqui oc é definido pelo loop
            
            # Buscamos o arquivo usando o índice que veio do JS
            chave_arquivo = f'arquivo_pdf_{idx}'
            arquivo = request.files.get(chave_arquivo)
            
            if arquivo:
                nome_seguro = secure_filename(arquivo.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
                nome_final = f"{timestamp}_{nome_seguro}"
                caminho_final_no_z = os.path.join(pasta_vinculo, nome_final)
                
                arquivo.save(caminho_final_no_z)
                
                # Injetamos o caminho no dicionário da ocorrência atual
                oc['caminho_pdf_individual'] = caminho_final_no_z
            else:
                oc.pop('caminho_pdf_individual', None)

        # Agora enviamos a lista 'ocorrencias' (que já contém os caminhos injetados) para a API
        payload = {
            "vinculo_id": vinculo_id,
            "ocorrencias": ocorrencias,
            "usuario_id": usuario_id
        }
        
        response = cadastrar_ocorrencia_manual_gevan_service(payload)
        return jsonify(response.json()), response.status_code

    except Exception as e:
        # Se o erro 'oc' aparecer aqui no log, é porque ele falhou dentro do loop
        print(f"Erro no processamento: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_licenca_premio_blueprint.route("/enviar_servidor_gefop", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def enviar_servidor_gefop():
    try:
        data = request.get_json()
        
        # Chama a API
        response = enviar_servidor_gefop_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/controle_lock_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def controle_lock_vinculo():
    try:
        data = request.get_json()
        
        # Uso do .get() para evitar KeyError caso a sessão expire ou mude
        data['usuario_id'] = session.get("usuario", {}).get("id")
        data['usuario_nome'] = session.get("servidor", {}).get("nome")

        if not data['usuario_id']:
            return jsonify({"status": "error", "message": "Sessão expirada. Faça login novamente."}), 401

        response = gerenciar_lock(data)
        
        # Tenta extrair o JSON da resposta da API
        try:
            api_data = response.json()
        except:
            # Se a API retornar algo que não é JSON (como um erro 405 ou 500 bruto)
            return jsonify({"status": "error", "message": f"Erro na API ({response.status_code})"}), response.status_code

        return jsonify(api_data), response.status_code

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/editar_ocorrencia_manual_gevan", methods=["POST"])
@login_requerido()
def editar_ocorrencia_manual_gevan():
    try:
        vinculo_id = request.form.get("vinculo_id")
        ocorrencias_json = request.form.get("ocorrencias")
        usuario_id = session.get("usuario", {}).get("id")

        if not vinculo_id or not ocorrencias_json:
            return jsonify({"status": "error", "message": "Dados incompletos"}), 400

        ocorrencias = json.loads(ocorrencias_json)
        
        pasta_vinculo = os.path.join(BASE_PATH_PDFS, str(vinculo_id))
        if not os.path.exists(pasta_vinculo):
            os.makedirs(pasta_vinculo)

        # O LOOP DEVE ENVOLVER TODA A LÓGICA DE ARQUIVO
        for oc in ocorrencias:
            idx = oc.get('temp_index') # Aqui oc é definido pelo loop
            
            # Buscamos o arquivo usando o índice que veio do JS
            chave_arquivo = f'arquivo_pdf_{idx}'
            arquivo = request.files.get(chave_arquivo)
            
            if arquivo:
                nome_seguro = secure_filename(arquivo.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
                nome_final = f"{timestamp}_{nome_seguro}"
                caminho_final_no_z = os.path.join(pasta_vinculo, nome_final)
                
                arquivo.save(caminho_final_no_z)
                
                # Injetamos o caminho no dicionário da ocorrência atual
                oc['caminho_pdf_individual'] = caminho_final_no_z
            else:
                oc['caminho_pdf_individual'] = None

        # Agora enviamos a lista 'ocorrencias' (que já contém os caminhos injetados) para a API
        payload = {
            "vinculo_id": vinculo_id,
            "ocorrencias": ocorrencias,
            "usuario_id": usuario_id
        }
        
        response = editar_ocorrencia_manual_gevan_service(payload)
        return jsonify(response.json()), response.status_code

    except Exception as e:
        # Se o erro 'oc' aparecer aqui no log, é porque ele falhou dentro do loop
        print(f"Erro no processamento: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Sem Ocorrências
@sistema_de_licenca_premio_blueprint.route("/marcar_sem_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def marcar_sem_ocorrencias():
    try:
        data = request.get_json()

        # Chama a API
        response = marcar_sem_ocorrencias_service(data)
        
        try:
            return jsonify(response.json()), response.status_code
        except Exception as e:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Página GEFOP
@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_gefop", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def cadastrar_ocorrencia_gefop():
    # 1. Captura parâmetros da URL
    query = request.args.get("query", default=None, type=str)
    cre_id = request.args.get("cre_id", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    sort = request.args.get("sort", default="posicao_rank", type=str)
    order = request.args.get("order", default="asc", type=str)
    page_size = 10

    usuario_id_logado = session.get("usuario", {}).get("id")
    
    # 2. Busca dados via API (Passando os novos parâmetros)
    try:
        resultado = buscar_dados_ranking_service(
            termo_busca=query, 
            apenas_verificados=True, # Diferencial da página GEFOP
            sort_column=sort, 
            sort_order=order, 
            cre_id=cre_id,
            usuario_id_logado=usuario_id_logado
        )
    except Exception as error:
        resultado = {"status": "error", "message": str(error)}

    dados_completos = resultado.get("data", []) if resultado.get("status") == "success" else []
    lista_cres = resultado.get("cres", [])

    # 3. Lógica de Paginação Manual
    total = len(dados_completos)
    paginas = max(1, (total + page_size - 1) // page_size)
    
    if page > paginas: page = paginas
    if page < 1: page = 1
        
    offset = (page - 1) * page_size
    dados_paginados = dados_completos[offset:offset + page_size]

    return render_template(
        "sistema_de_licenca_premio/cadastrar_ocorrencia_gefop/cadastrar_ocorrencia_gefop.html",
        hide_btn_voltar=True,
        dados=dados_paginados,
        total=total,
        paginas=paginas,
        pagina_atual=page,
        query=query,
        cres=lista_cres,
        selected_cre=cre_id,
        sort_column=sort,
        sort_order=order,
        usuario_id_logado=usuario_id_logado
    )

@sistema_de_licenca_premio_blueprint.route("/get_ocorrencias_manuais_vinculo", methods=["POST"])
@login_requerido()
def portal_get_ocorrencias_manuais_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = get_ocorrencias_manuais_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_lp_rhnet", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_cadastrar_ocorrencia_lp_rhnet():
    try:
        data = request.get_json()
        
        # O serviço agora retorna um DICT diretamente
        resultado = cadastrar_ocorrencia_lp_rhnet_service(data)
        
        if not resultado:
            return jsonify({"status": "error", "message": "Erro desconhecido no serviço Selenium"}), 500
            
        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/ver_pdf_gevan/<int:id_afastamento>")
@login_requerido()
def ver_pdf_gevan(id_afastamento):
    try:
        response = buscar_pdf_service(id_afastamento)
        if response.status_code != 200:
            return "Erro ao localizar metadados do arquivo", 404
        
        dados = response.json()
        caminho_no_servidor = dados.get('caminho')

        if not caminho_no_servidor or not os.path.exists(caminho_no_servidor):
            return "Arquivo físico não encontrado no diretório do Portal.", 404

        return send_file(
            caminho_no_servidor,
            mimetype='application/pdf',
            as_attachment=False
        )
    except Exception as e:
        return f"Erro interno: {str(e)}", 500

@sistema_de_licenca_premio_blueprint.route("/concluir_gefop")
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def concluir_gefop():
    try:
        data = request.get_json()
        
        # Chama a API
        response = concluir_gefop_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/get_ocorrencias_validadas_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_get_ocorrencias_validadas_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = get_ocorrencias_validadas_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/validar_ocorrencia_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_validar_ocorrencia_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = validar_ocorrencia_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500