# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from datetime import date
from io import BytesIO
import base64
from app.config.requests import requests_session
import os
import re
import json

from flask import Blueprint, flash, jsonify, redirect, render_template, request, send_file, session, url_for
from markupsafe import Markup, escape
from urllib.parse import urlencode

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from ...forms.sistema_de_licenca_premio.analise_sgdp.detalhes_requerimento import Detalhes_requerimento
from ...forms.sistema_de_licenca_premio.analise_sgdp.blocos_assinaturas import Encaminhar_documentos_bloco, Configs_blocos_assinaturas, BLOCOS_ASSINATURAS, BLOCOS_ORIGEM, Finaliza_blocos_assinaturas
from ...forms.sistema_de_licenca_premio.consulta_processo.detalhes_requerimento import Detalhes_requerimento_consulta
from app.services.sistema_de_licenca_premio.utils import (
    PROCESSO_DEBUG_LP,
    PROCESSOS_DEBUG_LP,
    USUARIO_LP_ATRIBUIDOR_SUPLIC,
    acesso_acoes_despacho_suplic_lp,
    acesso_acoes_gemos_lp,
    acesso_analise_final_lp,
    acesso_card_lancar_comunicar_lp,
    acesso_consulta_processo_lp,
    acesso_despachos_concessorios_lp,
    acesso_exclusivo_lp,
    acesso_processos_atribuidos_a_mim_lp,
    pode_usar_debug_sandbox_lp,
    formatar_data_br,
    mensagem_negacao_analise_final_lp,
    mensagem_negacao_despachos_concessorios_lp,
    pode_registrar_parecer_analise_final_lp,
    possui_acesso_desenvolvedor_lp,
    resposta_acesso_negado_pdf,
)
from ...forms.configs import SECRETARIA_DA_EDUCACAO, GERENTE_GEVAN, SUPERINTENDENTE_SGDP, SECRETARIA
from app.services.sistema_de_licenca_premio.despacho_suplic import (
    ID_PERDA_OBJETO,
    IDS_RECUSADOS_DESPACHO,
    MENSAGEM_MODELO_DESPACHO_INDISPONIVEL,
    MontagemDespachoSuplicError,
    conteudo_secoes_editado_ou_none,
    montar_conteudo_secoes_despacho_suplic,
    montar_preview_despacho_concessorio,
    resolver_template_preview_despacho,
)
from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_afastamentos_lp_calculo_service,
    buscar_dados_do_servidor_service,
    buscar_servidor_por_termo_lp_api,
    buscar_servidor_por_termo_lp_api,
    buscar_dados_ficha_bff_service,
    buscar_lp_averbacoes_calculo_service,
    buscar_lp_usufruidas_calculo_service,
    buscar_processos_atribuidos_a_mim_service,
    buscar_novos_sei_fila_bff_service,
    listar_analise_final_service,
    decidir_analise_final_service,
    montar_dados_ficha_de_analise,
    listar_analise_final_service,
    decidir_analise_final_service,
    montar_dados_ficha_de_analise,
    montar_form_ficha_gravada,
    get_link_processo_lp_service,
    get_link_documento_lp_service,
    limpar_evento_despacho_etapa_lp_service,
    substituir_evento_despacho_etapa_lp_service,
    limpar_evento_despacho_etapa_lp_service,
    substituir_evento_despacho_etapa_lp_service,
    validar_evento_documento_lp_service,
    listar_documentos_processo_lp_service,
    detalhar_documentos_processo_lp_service,
    verificar_assinaturas_e_encaminhar,
    verificar_encaminhar_processo_lp_service,
    salvar_dados_despacho_lp_service,
    recomendar_template_despacho_lp_bff_service,
    associar_vinculo_processo_lp_bff_service,
    sync_processos_sei_lp_service,
    aplicar_reconciliacao_lp_bff_service,
    voltar_para_correcao_lp_bff_service,
    popular_processos_sei_lp_bff_service,
    buscar_quinquenios_calculo_service,
    gerar_ficha_de_analise_pdf_bytes,
    salvar_dados_ficha_lp_bff_service,
    enviar_ficha_de_analise_lp_bff_service,
    gerar_preview_pdf_local_bytes,
    gerar_relatorio_de_modulacao_pdf_bytes,
    consultar_modulacao_despacho_gemos,
    estado_relatorio_de_modulacao_bff_service,
    enviar_despacho_gemos_bff_service,
    link_documento_despacho_gemos_bff_service,
    enviar_relatorio_de_modulacao_lp_bff_service,
    incluir_afastamento_lp_manual_calculo_service,
    listar_processos_atribuicao_service,
    consulta_processo_lp_service,
    preencher_vazios_consulta_lp_bff_service,
    marcar_nao_lp_consulta_lp_bff_service,
    editar_observacao_consulta_lp_bff_service,
    listar_despachos_concessorios_lp_bff_service,
    preparar_despacho_concessorio_lp_bff_service,
    gravar_numeros_despacho_concessorio_lp_bff_service,
    conferir_despacho_concessorio_lp_bff_service,
    enviar_despacho_concessorio_sei_bff_service,
    listar_blocos_assinatura_despacho_bff_service,
    incluir_despacho_concessorio_bloco_bff_service,
    historico_processo_lp_service,
    atribuir_processo_lp_portal_service,
    marcar_nao_lp_portal_service,
    buscar_registros_automaçoes,
    incluir_despachos_e_prints,
    inserir_sei_documento_indeferido_service,
    read_detalhes_requerimento_indefericao_doc_service,
    lista_requerimentos_analise_sgdp_service,
    read_analise_sgdp_detalhes_service,
    analise_sgdp_editar_detalhes_service,
    lista_filtros_requerimentos_lp_service,
    encaminhar_docs_blocos_service,
    retornar_ficha_analise_service,
    listar_blocos_assinaturas_service,
    buscar_conflitos_afastamentos_service,
    atualizar_registro_mensagem_de_conflito_service,
    checar_assinaturas_bloco_service,
    tramitar_documentos_bloco_service,
    editar_detalhes_consulta_service
)
from app.services.sistema_de_licenca_premio.despacho_gemos import (
    MontagemDespachoGemosError,
    modelo_despacho_gemos_valido,
    montar_conteudo_secoes_despacho_gemos,
    normalizar_conteudo_secoes_gemos,
)
from app.services.sistema_de_licenca_premio.debug_sandbox_lp import (
    atualizar_perfil_debug_sandbox_lp_bff,
    atualizar_processo_debug_sandbox_lp_bff,
    buscar_debug_sandbox_lp_bff,
)
from app.services.sistema_de_licenca_premio.calculo_vinculo_lp import (
    calcular_vinculo_lp_service,
    usuario_id_da_sessao,
)

from app.services.sistema_de_licenca_premio.incluir_licenca_premio_rhnet import incluir_licenca_premio_rhnet

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_licenca_premio_blueprint = Blueprint("sistema_de_licenca_premio", __name__)


@sistema_de_licenca_premio_blueprint.context_processor
def _inject_debug_sandbox_lp():
    return {
        "e_debug_sandbox_lp": pode_usar_debug_sandbox_lp(),
        "processo_debug_lp": PROCESSO_DEBUG_LP,
        "processos_debug_lp": list(PROCESSOS_DEBUG_LP),
    }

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


def _mensagem_flash_com_links(texto: str, links: list | None) -> Markup | str:
    """Um link usa o formato de hoje. Vários links identificam o vínculo."""
    pares = []
    for item in links or []:
        if isinstance(item, str):
            href, rotulo = item, ""
        elif isinstance(item, dict):
            href = item.get("href") or ""
            rotulo = item.get("rotulo") or ""
        else:
            continue
        href = str(href).strip()
        if href:
            pares.append((href, str(rotulo).strip()))
    if not pares:
        return texto
    if len(pares) == 1:
        return _mensagem_flash_com_link(texto, pares[0][0])
    partes = [escape(texto)]
    for href, rotulo in pares:
        ancora = "Abrir documento no SEI"
        if rotulo:
            ancora = f"Abrir documento no SEI ({rotulo})"
        partes.append(
            Markup(
                f' <a href="{escape(href)}" target="_blank" rel="noopener noreferrer">'
                f"{escape(ancora)}</a>."
            )
        )
    return Markup("").join(partes)


def _responder_pdf_inline(pdf_bytes: bytes, download_name: str):
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name=download_name,
    )
    response.headers["Content-Disposition"] = f'inline; filename="{download_name}"'
    return response


def _url_fila_processos_atribuidos(analista_id: str = "") -> str:
    """Listagem. Com id numérico, o endereço mantém a pessoa da fila."""
    texto = (analista_id or "").strip()
    if texto.isdigit() and int(texto) > 0:
        return url_for(
            "sistema_de_licenca_premio.processos_atribuidos_a_mim",
            analista_id=texto,
        )
    return url_for("sistema_de_licenca_premio.processos_atribuidos_a_mim")


@sistema_de_licenca_premio_blueprint.route("/ficha_de_analise", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def ficha_de_analise_page():
    """Página da ficha de análise LP (substitui o sistema legado em Access)."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_ficha_negada(json_response=False)

    vinculo = (request.args.get("vinculo") or "").strip()
    vinculo_id = (request.args.get("vinculo_id") or "").strip()
    processo = (request.args.get("processo") or "").strip()
    processo_lp_id = (request.args.get("processo_lp_id") or "").strip()
    cpf = (request.args.get("cpf") or "").strip()
    nivel_acesso_id = session.get("nivel_acesso_atual", {}).get("id", 0)

    voltar_href = url_for("home_page.home")
    if processo:
        voltar_href = _url_fila_processos_atribuidos(
            request.args.get("analista_id") or ""
        )

    if processo and vinculo_id:
        try:
            previa = buscar_dados_ficha_bff_service(vinculo_id, processo, processo_lp_id)
        except ValueError as error:
            flash(str(error), "error")
            return redirect(voltar_href)
        if previa.get("http_status") == 409:
            flash(
                previa.get("message")
                or "Há mais de uma linha ativa para este processo. Escolha a linha na listagem.",
                "warning",
            )
            return redirect(voltar_href)

    return render_template(
        "sistema_de_licenca_premio/home/pagina_ficha_de_analise.html",
        vinculo=vinculo,
        vinculo_id=vinculo_id,
        processo=processo,
        processo_lp_id=processo_lp_id,
        cpf=cpf,
        nivel_acesso_id=nivel_acesso_id,
        pode_enviar_sei=bool(processo and vinculo_id),
        voltar_href=voltar_href,
    )


@sistema_de_licenca_premio_blueprint.route("/buscar_dados_ficha", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_dados_ficha():
    """
    BFF: retorna dados consolidados para pré-preenchimento da ficha de análise LP.

    Body JSON: {"vinculo_id": <int>, "processo": "<protocolo-sei ou vazio>"}
    """
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_dados_ficha_bff_service(
            vinculo_id=payload.get("vinculo_id"),
            processo=payload.get("processo"),
            processo_lp_id=payload.get("processo_lp_id"),
        )
        status_code = resultado.get("http_status") or (
            200 if resultado.get("status") == "success" else 500
        )
        if status_code == 409:
            flash(resultado.get("message") or "Não foi possível abrir a ficha.", "warning")
            resultado["reload"] = True
        return jsonify(resultado), status_code
    except ValueError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/relatorio_de_modulacao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def relatorio_de_modulacao_page():
    """Análise GEMOS: card do servidor, PDF e despacho editável depois do anexo."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=False)

    vinculo_id = (request.args.get("vinculo_id") or "").strip()
    processo = (request.args.get("processo") or "").strip()
    listagem = _url_fila_processos_atribuidos(
        request.args.get("analista_id") or ""
    )

    if not processo or not vinculo_id:
        if processo and not vinculo_id:
            flash(
                "Processo sem vínculo. Associe o interessado antes de analisar a modulação.",
                "error",
            )
        else:
            flash(
                "Informe o processo e o vínculo para analisar a modulação.",
                "error",
            )
        return redirect(listagem)

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        flash("Vínculo inválido.", "error")
        return redirect(listagem)

    estado = estado_relatorio_de_modulacao_bff_service(processo, vinculo_id_int)
    pode_enviar_despacho = False
    despacho_gravado = False
    eventos_para_citar: list = []
    if estado.get("status") != "success":
        mensagem = estado.get("message") or "Não foi possível abrir o relatório de modulação."
        http_status = estado.get("http_status") or 500
        if http_status in (400, 403, 404):
            flash(mensagem, "error")
            return redirect(listagem)
        flash(mensagem, "warning")
    else:
        despacho_gravado = bool(estado.get("despacho_gravado"))
        pode_enviar_despacho = bool(estado.get("anexo_gravado")) and not despacho_gravado
        if isinstance(estado.get("eventos"), list):
            eventos_para_citar = estado.get("eventos")

    return render_template(
        "sistema_de_licenca_premio/home/pagina_relatorio_de_modulacao.html",
        vinculo_id=vinculo_id,
        processo=processo,
        pode_enviar_despacho=pode_enviar_despacho,
        despacho_gravado=despacho_gravado,
        eventos_para_citar=eventos_para_citar,
        voltar_href=listagem,
    )


def _resposta_atribuir_processo_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para atribuir processos."
    if json_response:
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def atribuir_processo():
    """Listagem de processos SEI para criação de despacho."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return _resposta_atribuir_processo_negada(json_response=False)
    return render_template(
        "sistema_de_licenca_premio/home/atribuir_processo.html",
        url_listar=url_for("sistema_de_licenca_premio.atribuir_processo_listar"),
        url_sync=url_for("sistema_de_licenca_premio.sync_processos_sei"),
        url_reconciliar=url_for("sistema_de_licenca_premio.aplicar_reconciliacao"),
        url_atribuir=url_for("sistema_de_licenca_premio.atribuir_processo_atribuir"),
        url_marcar_nao_lp=url_for("sistema_de_licenca_premio.atribuir_processo_marcar_nao_lp"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        voltar_href=url_for("home_page.home"),
    )


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def atribuir_processo_listar():
    """Proxy que encaminha a listagem de processos SEI para a API SGDP."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return _resposta_atribuir_processo_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = listar_processos_atribuicao_service(
            filtro_atribuicao=payload.get("filtro_atribuicao"),
            numero_processo=payload.get("numero_processo"),
            filtro_status=payload.get("filtro_status"),
            filtro_cre=payload.get("filtro_cre"),
            filtro_unidade=payload.get("filtro_unidade"),
        )
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


def _resposta_consulta_processo_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para consultar processos."
    if json_response:
        return jsonify({"status": "error", "message": mensagem}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


def _resposta_acoes_despacho_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para as ações de despacho SUPLIC."
    if json_response:
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


def _resposta_acoes_ficha_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para a ficha de análise."
    if json_response:
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


def _resposta_acoes_gemos_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para o relatório de modulação."
    if json_response:
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


@sistema_de_licenca_premio_blueprint.route("/consulta_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def consulta_processo():
    """Listagem da linha vigente de ProcessoLP."""
    detalhes_requerimento = Detalhes_requerimento_consulta()

    if not acesso_consulta_processo_lp():
        return _resposta_consulta_processo_negada(json_response=False)
    return render_template(
        "sistema_de_licenca_premio/home/consulta_processo.html",
        url_listar=url_for("sistema_de_licenca_premio.consulta_processo_listar"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_historico=url_for("sistema_de_licenca_premio.historico_processo_lp"),
        url_associar=url_for("sistema_de_licenca_premio.associar_vinculo_processo"),
        url_preencher_vazios=url_for(
            "sistema_de_licenca_premio.consulta_processo_preencher_vazios"
        ),
        url_marcar_nao_lp=url_for(
            "sistema_de_licenca_premio.consulta_processo_marcar_nao_lp"
        ),
        url_editar_observacao=url_for(
            "sistema_de_licenca_premio.consulta_processo_editar_observacao"
        ),
        url_reconciliar=url_for("sistema_de_licenca_premio.aplicar_reconciliacao"),
        url_correcao=url_for("sistema_de_licenca_premio.voltar_para_correcao"),
        pode_reabrir_ciclo=acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC),
        pode_ver_detalhes=acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC),
        voltar_href=url_for("home_page.home"),
        detalhes_requerimento=detalhes_requerimento
    )


@sistema_de_licenca_premio_blueprint.route("/consulta_processo/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def consulta_processo_listar():
    """Proxy BFF da Consulta de Processo."""
    if not acesso_consulta_processo_lp():
        return _resposta_consulta_processo_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = consulta_processo_lp_service(
            filtro_atribuicao=payload.get("filtro_atribuicao"),
            numero_processo=payload.get("numero_processo"),
            filtro_status=payload.get("filtro_status"),
            filtro_cre=payload.get("filtro_cre"),
            filtro_unidade=payload.get("filtro_unidade"),
            termo_servidor=payload.get("termo_servidor"),
            busca=payload.get("busca"),
        )
        status_code = resultado.pop("http_status", None)
        if status_code is None:
            status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


def _responder_preencher_edicao_lp(resultado):
    """
    Resposta do Editar.

    Sem gravação e sem reload, a mensagem fica no modal.
    Com reload, grava o flash e a página recarrega.
    """
    if not isinstance(resultado, dict):
        resultado = {
            "status": "error",
            "message": "Resposta inválida da API.",
        }
    http = resultado.pop("http_status", None)
    if http is None:
        http = 200 if resultado.get("status") == "success" else 500
    mensagem = resultado.get("message") or "Erro ao gravar os dados do processo."
    recarregar = bool(resultado.get("reload"))
    if resultado.get("alterou") is False and not recarregar:
        return jsonify({
            "status": "success",
            "message": mensagem,
            "alterou": False,
            "reload": False,
        }), 200
    categoria = resultado.get("flash")
    if categoria not in ("error", "warning", "success", "info"):
        categoria = "success" if resultado.get("status") == "success" else "error"
    flash(mensagem, categoria)
    return jsonify({
        "status": resultado.get("status") or "error",
        "message": mensagem,
        "reload": True,
    }), http


@sistema_de_licenca_premio_blueprint.route(
    "/consulta_processo/preencher_vazios",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def consulta_processo_preencher_vazios():
    """Grava a linha da Consulta. Não chama o SEI."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    if isinstance(payload, dict):
        payload.pop("origem", None)
    try:
        resultado = preencher_vazios_consulta_lp_bff_service(payload)
    except Exception:
        flash("Erro ao gravar os dados do processo.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao gravar os dados do processo.",
            "reload": True,
        }), 500
    return _responder_preencher_edicao_lp(resultado)


@sistema_de_licenca_premio_blueprint.route(
    "/consulta_processo/marcar_nao_lp",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def consulta_processo_marcar_nao_lp():
    """Invalida a linha vigente da Consulta e grava o status 0."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = marcar_nao_lp_consulta_lp_bff_service(
            payload.get("processo"),
            payload.get("processo_lp_id"),
        )
    except Exception:
        flash("Erro ao marcar processo como não é LP.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao marcar processo como não é LP.",
            "reload": True,
        }), 500

    http = resultado.pop("http_status", None)
    if http is None:
        http = 200 if resultado.get("status") == "success" else 500
    mensagem = resultado.get("message") or "Erro ao marcar processo como não é LP."
    if resultado.get("status") == "success":
        flash(mensagem, "success")
    else:
        flash(mensagem, "error")
    return jsonify({
        "status": resultado.get("status") or "error",
        "message": mensagem,
        "reload": True,
    }), http


@sistema_de_licenca_premio_blueprint.route(
    "/consulta_processo/editar_observacao",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def consulta_processo_editar_observacao():
    """Grava só a nota interna. O mesmo gate de quem abre a Consulta."""
    if not acesso_consulta_processo_lp():
        mensagem = "O usuário não possui permissão para consultar processos."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    payload = request.get_json(silent=True) or {}
    try:
        resultado = editar_observacao_consulta_lp_bff_service(
            payload.get("processo"),
            payload.get("processo_lp_id"),
            payload.get("observacao"),
        )
    except Exception:
        flash("Erro ao gravar a observação.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao gravar a observação.",
            "reload": True,
        }), 500

    http = resultado.pop("http_status", None)
    if http is None:
        http = 200 if resultado.get("status") == "success" else 500
    mensagem = resultado.get("message") or "Erro ao gravar a observação."
    if resultado.get("status") == "success":
        flash(mensagem, "success")
    else:
        flash(mensagem, "error")
    return jsonify({
        "status": resultado.get("status") or "error",
        "message": mensagem,
        "reload": True,
    }), http


def _resposta_despachos_concessorios_negada(json_response: bool):
    mensagem = mensagem_negacao_despachos_concessorios_lp()
    if json_response:
        return jsonify({"status": "error", "message": mensagem}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


def _responder_flash_despacho(resultado: dict, mensagem_padrao: str):
    """Sucesso e falha com documento já gravado recarregam e usam flash."""
    recarregar = resultado.get("status") == "success" or bool(resultado.get("recarregar"))
    if not recarregar:
        mensagem = resultado.get("message") or mensagem_padrao
        http = resultado.get("http_status") or 400
        return jsonify({
            "status": "error",
            "message": mensagem,
            "code": resultado.get("code"),
        }), http

    mensagem = resultado.get("message") or mensagem_padrao
    if resultado.get("status") == "success":
        categoria = "success"
    elif resultado.get("code") == "outro_bloco":
        categoria = "error"
    else:
        categoria = "warning"
    flash(mensagem, categoria)
    return jsonify({
        "status": resultado.get("status") or "success",
        "message": mensagem,
        "code": resultado.get("code"),
        "reload": True,
    })


def _json_bff_lp(resultado: dict, mensagem_padrao: str):
    http = resultado.pop("http_status", None)
    if http is None:
        http = 200 if resultado.get("status") == "success" else 500
    if resultado.get("status") != "success" and not resultado.get("message"):
        resultado["message"] = mensagem_padrao
    return jsonify(resultado), http


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios():
    """Fila para o analista final rever o despacho concessório."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=False)
    return render_template(
        "sistema_de_licenca_premio/home/despachos_concessorios.html",
        url_listar=url_for("sistema_de_licenca_premio.despachos_concessorios_listar"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_historico=url_for("sistema_de_licenca_premio.historico_processo_lp"),
        url_associar=url_for("sistema_de_licenca_premio.associar_vinculo_processo"),
        url_preencher_vazios=url_for(
            "sistema_de_licenca_premio.despachos_concessorios_preencher_vazios"
        ),
        url_marcar_nao_lp=url_for(
            "sistema_de_licenca_premio.despachos_concessorios_marcar_nao_lp"
        ),
        url_preparar=url_for("sistema_de_licenca_premio.despachos_concessorios_preparar"),
        url_preview=url_for("sistema_de_licenca_premio.despachos_concessorios_preview"),
        url_visualizar=url_for("sistema_de_licenca_premio.despachos_concessorios_visualizar"),
        url_conferir=url_for("sistema_de_licenca_premio.despachos_concessorios_conferir"),
        url_enviar_sei=url_for("sistema_de_licenca_premio.despachos_concessorios_enviar_sei"),
        url_link_documento=url_for("sistema_de_licenca_premio.get_link_documento"),
        url_popular=url_for("sistema_de_licenca_premio.popular_processos_sei"),
        voltar_href=url_for("home_page.home"),
    )


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_listar():
    """Proxy da listagem. O status vazio abre em Todos."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = listar_despachos_concessorios_lp_bff_service({
            "filtro_atribuicao": payload.get("filtro_atribuicao"),
            "numero_processo": payload.get("numero_processo"),
            "filtro_status": payload.get("filtro_status"),
            "filtro_cre": payload.get("filtro_cre"),
            "filtro_unidade": payload.get("filtro_unidade"),
            "termo_servidor": payload.get("termo_servidor"),
            "busca": payload.get("busca"),
        })
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500
    return _json_bff_lp(resultado, "Erro ao listar despachos concessórios.")


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/preparar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_preparar():
    """Estado do modal. Erro fica no modal, sem reload."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = preparar_despacho_concessorio_lp_bff_service(
            payload.get("processo"),
            payload.get("processo_lp_id"),
        )
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao preparar o despacho concessório.",
        }), 500
    return _json_bff_lp(resultado, "Erro ao preparar o despacho concessório.")


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/preview", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_preview():
    """HTML só leitura do concessório. Não grava o que foi digitado."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = str(dados.get("processo") or "").strip()
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    try:
        nome_analista = (session.get("servidor") or {}).get("nome")
        secoes, template_id = montar_preview_despacho_concessorio(
            processo,
            nome_analista,
            dados.get("processo_lp_id"),
        )
    except MontagemDespachoSuplicError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception:
        return jsonify({"status": "error", "message": "Erro ao montar o preview do despacho."}), 500
    return jsonify({
        "status": "success",
        "conteudo_secoes": secoes,
        "template_id": template_id,
    })


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/visualizar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_visualizar():
    """Grava números válidos e, se o preview fechar, devolve o erro sem reload."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = str(dados.get("processo") or "").strip()
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    try:
        gravado = gravar_numeros_despacho_concessorio_lp_bff_service({
            "processo": processo,
            "processo_lp_id": dados.get("processo_lp_id"),
            "evento_requerimento": dados.get("evento_requerimento"),
            "evento_ficha_analise": dados.get("evento_ficha_analise"),
            "evento_despacho_concessorio": dados.get("evento_despacho_concessorio"),
        })
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao gravar os números do despacho.",
        }), 500
    if gravado.get("status") != "success":
        http = gravado.pop("http_status", None) or 400
        return jsonify({
            "status": "error",
            "message": gravado.get("message") or "Número inválido.",
        }), http
    try:
        nome_analista = (session.get("servidor") or {}).get("nome")
        secoes, template_id = montar_preview_despacho_concessorio(
            processo,
            nome_analista,
            dados.get("processo_lp_id"),
        )
    except MontagemDespachoSuplicError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
            "gravou": gravado.get("gravou"),
            "zerou_visto": gravado.get("zerou_visto"),
        }), 400
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao montar o preview do despacho.",
            "gravou": gravado.get("gravou"),
        }), 500
    return jsonify({
        "status": "success",
        "conteudo_secoes": secoes,
        "template_id": template_id,
        "gravou": gravado.get("gravou"),
        "zerou_visto": gravado.get("zerou_visto"),
    })


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/conferir", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_conferir():
    """OK grava quem e quando. Erro fica no modal, sem reload."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = conferir_despacho_concessorio_lp_bff_service(
            payload.get("processo"),
            payload.get("processo_lp_id"),
        )
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao marcar o despacho como certo.",
        }), 500
    return _json_bff_lp(resultado, "Erro ao marcar o despacho como certo.")


@sistema_de_licenca_premio_blueprint.route("/despachos_concessorios/enviar_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_enviar_sei():
    """Inclui o preview do concessório no SEI. Erro fica no modal, sem reload."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = str(dados.get("processo") or "").strip()
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    try:
        preparo = preparar_despacho_concessorio_lp_bff_service(
            processo,
            dados.get("processo_lp_id"),
        )
        if preparo.get("status") != "success":
            return jsonify({
                "status": "error",
                "message": preparo.get("message") or "Não foi possível preparar o despacho.",
            }), preparo.get("http_status") or 400
        nome_analista = (session.get("servidor") or {}).get("nome")
        secoes_editadas = conteudo_secoes_editado_ou_none(dados.get("conteudo_secoes"))
        if secoes_editadas is None:
            secoes, template_id = montar_preview_despacho_concessorio(
                processo,
                nome_analista,
                dados.get("processo_lp_id"),
            )
        else:
            template_id = str(preparo.get("template_id") or "").strip()
            if not template_id:
                return jsonify({
                    "status": "error",
                    "message": "Modelo do despacho não encontrado.",
                }), 400
            secoes = secoes_editadas
        resultado = enviar_despacho_concessorio_sei_bff_service({
            "processo": processo,
            "processo_lp_id": dados.get("processo_lp_id"),
            "vinculo_id": preparo.get("vinculo_id"),
            "evento_requerimento": preparo.get("evento_requerimento"),
            "evento_ficha_analise": preparo.get("evento_ficha_analise"),
            "evento_despacho_concessorio": preparo.get("evento_despacho_concessorio"),
            "template_id": template_id,
            "id_bloco": dados.get("id_bloco"),
            "conteudo_secoes": secoes,
        })
    except MontagemDespachoSuplicError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao enviar o despacho ao SEI.",
        }), 500
    return _responder_flash_despacho(resultado, "Erro ao enviar o despacho ao SEI.")


@sistema_de_licenca_premio_blueprint.route(
    "/despachos_concessorios/preencher_vazios",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_preencher_vazios():
    """O Editar desta página. Trocar a pessoa atribui no SEI antes de gravar."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    if isinstance(payload, dict):
        payload["origem"] = "despachos"
    try:
        resultado = preencher_vazios_consulta_lp_bff_service(payload)
    except Exception:
        flash("Erro ao gravar os dados do processo.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao gravar os dados do processo.",
            "reload": True,
        }), 500
    return _responder_preencher_edicao_lp(resultado)


@sistema_de_licenca_premio_blueprint.route(
    "/despachos_concessorios/marcar_nao_lp",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def despachos_concessorios_marcar_nao_lp():
    """Não é LP pela fila. O processo sai desta lista, como na Consulta."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = marcar_nao_lp_consulta_lp_bff_service(
            payload.get("processo"),
            payload.get("processo_lp_id"),
        )
    except Exception:
        flash("Erro ao marcar processo como não é LP.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao marcar processo como não é LP.",
            "reload": True,
        }), 500
    http = resultado.pop("http_status", None)
    if http is None:
        http = 200 if resultado.get("status") == "success" else 500
    mensagem = resultado.get("message") or "Erro ao marcar processo como não é LP."
    if resultado.get("status") == "success":
        flash(mensagem, "success")
    else:
        flash(mensagem, "error")
    return jsonify({
        "status": resultado.get("status") or "error",
        "message": mensagem,
        "reload": True,
    }), http


@sistema_de_licenca_premio_blueprint.route("/historico_processo_lp", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def historico_processo_lp():
    """Proxy BFF do histórico do ProcessoLP vigente."""
    if not acesso_consulta_processo_lp():
        return _resposta_consulta_processo_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = historico_processo_lp_service(
            processo=payload.get("processo"),
            processo_lp_id=payload.get("processo_lp_id"),
        )
        status_code = resultado.pop("http_status", None)
        if status_code is None:
            status_code = 200 if resultado.get("status") == "success" else 500
        if status_code == 409:
            flash(resultado.get("message") or "Não foi possível abrir o histórico.", "warning")
            resultado["reload"] = True
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo/atribuir", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def atribuir_processo_atribuir():
    """Proxy: atribui processo no SEI e persiste em SGDP_SISTEMA_LP_PROCESSOS."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return _resposta_atribuir_processo_negada(json_response=True)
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


@sistema_de_licenca_premio_blueprint.route("/atribuir_processo/marcar_nao_lp", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def atribuir_processo_marcar_nao_lp():
    """Proxy: marca o processo como não sendo de Licença Prêmio (status 0)."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return _resposta_atribuir_processo_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = marcar_nao_lp_portal_service(processo=payload.get("processo"))
        status_code = resultado.pop("http_status", None)
        if status_code is None:
            status_code = 200 if resultado.get("status") == "success" else 500

        mensagem = resultado.get("message") or "Processo marcado como não é LP."
        if resultado.get("status") == "success":
            flash(mensagem, "success")
            return jsonify({**resultado, "reload": True}), status_code

        flash(mensagem, "error")
        return jsonify({**resultado, "reload": True}), status_code
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


def _resposta_processos_atribuidos_a_mim_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para Processos Atribuídos a Mim."
    if json_response:
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


@sistema_de_licenca_premio_blueprint.route("/processos_atribuidos_a_mim", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def processos_atribuidos_a_mim():
    """Listagem de processos LP atribuídos ao usuário logado."""
    if not acesso_processos_atribuidos_a_mim_lp():
        return _resposta_processos_atribuidos_a_mim_negada(json_response=False)
    if not acesso_processos_atribuidos_a_mim_lp():
        return _resposta_processos_atribuidos_a_mim_negada(json_response=False)
    return render_template(
        "sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html",
        url_listar=url_for("sistema_de_licenca_premio.processos_atribuidos_a_mim_listar"),
        url_buscar_novos=url_for("sistema_de_licenca_premio.buscar_novos_sei_fila"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_salvar_despacho=url_for("sistema_de_licenca_premio.salvar_dados_despacho"),
        url_validar_evento_documento=url_for("sistema_de_licenca_premio.validar_evento_documento"),
        url_listar_documentos_processo=url_for("sistema_de_licenca_premio.listar_documentos_processo"),
        url_detalhar_documentos_processo=url_for("sistema_de_licenca_premio.detalhar_documentos_processo"),
        url_verificar_encaminhar=url_for("sistema_de_licenca_premio.verificar_encaminhar_processo"),
        url_link_documento=url_for("sistema_de_licenca_premio.get_link_documento"),
        url_limpar_evento_despacho=url_for(
            "sistema_de_licenca_premio.limpar_evento_despacho_etapa"
        ),
        url_substituir_evento_despacho=url_for(
            "sistema_de_licenca_premio.substituir_evento_despacho_etapa"
        ),
        url_ficha_analise=url_for("sistema_de_licenca_premio.ficha_de_analise_page"),
        url_relatorio_de_modulacao=url_for("sistema_de_licenca_premio.relatorio_de_modulacao_page"),
        url_editar_observacao=url_for(
            "sistema_de_licenca_premio.consulta_processo_editar_observacao"
        ),
        voltar_href=url_for("home_page.home"),
        secretaria_da_educacao=SECRETARIA_DA_EDUCACAO,
        gerente_gevan=GERENTE_GEVAN,
        superintendente_sgdp=SUPERINTENDENTE_SGDP,
        secretaria=SECRETARIA
    )


@sistema_de_licenca_premio_blueprint.route("/processos_atribuidos_a_mim/listar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def processos_atribuidos_a_mim_listar():
    """Proxy que encaminha a listagem de processos atribuídos ao usuário para a API SGDP."""
    if not acesso_processos_atribuidos_a_mim_lp():
        return _resposta_processos_atribuidos_a_mim_negada(json_response=True)
    try:
        payload = request.get_json(silent=True) or {}
        resultado = buscar_processos_atribuidos_a_mim_service(
            analista_id=payload.get("analista_id"),
        )
        if resultado.get("pessoa_nao_encontrada"):
            flash(
                resultado.get("message")
                or "Pessoa não encontrada. Exibindo os processos atribuídos a você.",
                "warning",
            )
            return jsonify({
                "status": "success",
                "pessoa_nao_encontrada": True,
                "reload": True,
                "redirect": url_for(
                    "sistema_de_licenca_premio.processos_atribuidos_a_mim"
                ),
            }), 200
        status_code = 200 if resultado.get("status") == "success" else (
            resultado.get("http_status") or 500
        )
        return jsonify(resultado), status_code
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


def _mensagem_busca_novos_sei(incluidos: int, falhas: int) -> tuple[str, str]:
    """Texto e categoria do flash ao terminar a busca de processos novos."""
    if falhas > 0:
        if incluidos == 0:
            entrou = "Nenhum entrou"
        elif incluidos == 1:
            entrou = "1 entrou"
        else:
            entrou = f"{incluidos} entraram"
        falhou = "1 falhou" if falhas == 1 else f"{falhas} falharam"
        return f"{entrou} e {falhou}.", "warning"
    if incluidos == 0:
        return "Não há novos processos de Licença-Prêmio atribuídos a você", "success"
    if incluidos == 1:
        return "1 processo novo incluído.", "success"
    return f"{incluidos} processos novos incluídos.", "success"


@sistema_de_licenca_premio_blueprint.route(
    "/processos_atribuidos_a_mim/buscar_novos_sei",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_novos_sei_fila():
    """Proxy de uma etapa da busca de processos novos da fila. Flash no fim."""
    if not acesso_processos_atribuidos_a_mim_lp():
        return _resposta_processos_atribuidos_a_mim_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_novos_sei_fila_bff_service(payload)
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500

    if resultado.get("status") != "success":
        mensagem = resultado.get("message") or "Erro ao buscar processos novos no SEI."
        flash(mensagem, "error")
        status_code = resultado.get("http_status") or 500
        if status_code < 400:
            status_code = 500
        return jsonify({**resultado, "message": mensagem, "reload": True}), status_code

    etapa = str(payload.get("etapa") or "listar").strip()
    if etapa != "fim":
        return jsonify(resultado), 200

    mensagem, categoria = _mensagem_busca_novos_sei(
        _contador_sync(resultado.get("incluidos")),
        _contador_sync(resultado.get("falhas")),
    )
    flash(mensagem, categoria)
    return jsonify({**resultado, "message": mensagem, "reload": True}), 200


def _resposta_analise_final_negada(json_response: bool):
    mensagem = mensagem_negacao_analise_final_lp()
    flash(mensagem, "error")
    if json_response:
        return jsonify({
            "status": "error",
            "message": mensagem,
            "reload": True,
            "redirect": url_for("home_page.home"),
        }), 403
    return redirect(url_for("home_page.home"))


def _http_bff_lp(resultado: dict) -> int:
    if resultado.get("status") == "success":
        return 200
    return resultado.get("http_status") or 500


def _linha_analise_final(processo: str, processo_lp_id: str = ""):
    """Localiza a linha do status 6. Devolve (linha, erro, http)."""
    resultado = listar_analise_final_service()
    http = _http_bff_lp(resultado)
    if resultado.get("status") != "success":
        mensagem = resultado.get("message") or "Erro ao consultar a Análise Final."
        return None, mensagem, http
    iguais = [
        row for row in (resultado.get("rows") or [])
        if str((row or {}).get("processo") or "") == processo
    ]
    if processo_lp_id:
        for row in iguais:
            if str((row or {}).get("processo_lp_id") or "") == processo_lp_id:
                return row, None, 200
        return None, "Processo não está na Análise Final.", 404
    if len(iguais) > 1:
        return None, (
            "Há mais de uma linha ativa para este processo. Escolha a linha na listagem."
        ), 409
    if len(iguais) == 1:
        return iguais[0], None, 200
    return None, "Processo não está na Análise Final.", 404


@sistema_de_licenca_premio_blueprint.route("/analise_final", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def analise_final():
    """Listagem dos processos no status Análise Final."""
    if not acesso_analise_final_lp():
        return _resposta_analise_final_negada(json_response=False)
    return render_template(
        "sistema_de_licenca_premio/home/analise_final.html",
        url_listar=url_for("sistema_de_licenca_premio.analise_final_listar"),
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_analisar=url_for("sistema_de_licenca_premio.analise_final_processo"),
    )


@sistema_de_licenca_premio_blueprint.route(
    "/analise_final/listar",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def analise_final_listar():
    """Proxy da fila do status 6."""
    if not acesso_analise_final_lp():
        return _resposta_analise_final_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = listar_analise_final_service(
            filtro_atribuicao=payload.get("filtro_atribuicao"),
            numero_processo=payload.get("numero_processo"),
            filtro_cre=payload.get("filtro_cre"),
            filtro_unidade=payload.get("filtro_unidade"),
            termo_servidor=payload.get("termo_servidor"),
            busca=payload.get("busca"),
        )
        return jsonify(resultado), _http_bff_lp(resultado)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


@sistema_de_licenca_premio_blueprint.route(
    "/analise_final/processo",
    methods=["GET"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def analise_final_processo():
    """Página do parecer: dados da ficha gravada e botões Favorável / Desfavorável."""
    if not acesso_analise_final_lp():
        return _resposta_analise_final_negada(json_response=False)

    processo = (request.args.get("processo") or "").strip()
    processo_lp_id = (request.args.get("processo_lp_id") or "").strip()
    if not processo:
        flash("Processo não informado.", "error")
        return redirect(url_for("sistema_de_licenca_premio.analise_final"))

    linha, mensagem, http = _linha_analise_final(processo, processo_lp_id)
    if http == 403:
        flash(mensagem, "error")
        return redirect(url_for("home_page.home"))
    if http == 409:
        flash(mensagem, "warning")
        return redirect(url_for("sistema_de_licenca_premio.analise_final"))
    if not linha:
        flash(mensagem, "error")
        return redirect(url_for("sistema_de_licenca_premio.analise_final"))

    vinculo_id = linha.get("vinculo_id")
    tem_vinculo = bool(vinculo_id)
    ficha = {}
    erro_ficha = ""
    if tem_vinculo:
        try:
            resposta = buscar_dados_ficha_bff_service(
                vinculo_id,
                processo,
                processo_lp_id,
            )
            if resposta.get("status") != "success":
                raise RuntimeError(resposta.get("message") or "Erro ao buscar a ficha.")
            form = montar_form_ficha_gravada(resposta.get("data") or {})
            ficha = montar_dados_ficha_de_analise(form, vinculo_id)
        except Exception as error:
            erro_ficha = str(error) or "Erro ao montar a ficha."

    pode_registrar_parecer = pode_registrar_parecer_analise_final_lp()
    return render_template(
        "sistema_de_licenca_premio/home/analise_final_processo.html",
        processo=processo,
        processo_lp_id=str((linha or {}).get("processo_lp_id") or processo_lp_id),
        tem_vinculo=tem_vinculo,
        ficha=ficha,
        erro_ficha=erro_ficha,
        formatar_data_br=formatar_data_br,
        pode_registrar_parecer=pode_registrar_parecer,
        url_link_processo=url_for("sistema_de_licenca_premio.get_link_processo"),
        url_decidir=url_for("sistema_de_licenca_premio.analise_final_decidir"),
        url_listagem=url_for("sistema_de_licenca_premio.analise_final"),
        hide_btn_voltar=True
        
    )


@sistema_de_licenca_premio_blueprint.route(
    "/analise_final/decidir",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def analise_final_decidir():
    """Registra o parecer e redireciona para a listagem com flash."""
    if not acesso_analise_final_lp():
        return _resposta_analise_final_negada(json_response=True)
    if not pode_registrar_parecer_analise_final_lp():
        mensagem = "O parecer é registrado pelo analista final e pelo desenvolvedor."
        flash(mensagem, "error")
        return jsonify({
            "status": "error",
            "message": mensagem,
            "reload": True,
            "redirect": url_for("sistema_de_licenca_premio.analise_final"),
        }), 403

    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    decisao = (dados.get("decisao") or "").strip()
    if not processo:
        flash("Processo não informado.", "error")
        return jsonify({
            "status": "error",
            "message": "Processo não informado.",
            "reload": True,
            "redirect": url_for("sistema_de_licenca_premio.analise_final"),
        }), 400

    try:
        resultado = decidir_analise_final_service(
            processo,
            decisao,
            dados.get("processo_lp_id"),
        )
    except Exception:
        flash("Erro ao registrar o parecer.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao registrar o parecer.",
            "reload": True,
            "redirect": url_for("sistema_de_licenca_premio.analise_final"),
        }), 500

    http = _http_bff_lp(resultado)
    mensagem = resultado.get("message") or "Erro ao registrar o parecer."
    if resultado.get("status") == "success":
        flash(mensagem, "success")
    else:
        flash(mensagem, "error")
    return jsonify({
        "status": resultado.get("status") or "error",
        "message": mensagem,
        "reload": True,
        "redirect": url_for("sistema_de_licenca_premio.analise_final"),
    }), http


@sistema_de_licenca_premio_blueprint.route("/associar_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def associar_vinculo_processo():
    """Proxy BFF: grava vinculo_id no ProcessoLP sem incluir documento no SEI."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    vinculo_id = dados.get("vinculo_id")
    processo = (dados.get("processo") or "").strip()
    def _erro_associar(mensagem, http_status):
        """Erro da troca de vínculo sai no modal de flash, não no aviso da página."""
        flash(mensagem, "error")
        return jsonify({
            "status": "error",
            "message": mensagem,
            "reload": True,
        }), http_status

    if vinculo_id in (None, "", 0):
        return _erro_associar("Selecione um vínculo.", 400)
    if not processo:
        return _erro_associar("Processo não informado.", 400)
    recarregar = dados.get("recarregar") is True
    try:
        corpo = {
            "processo": processo,
            "vinculo_id": vinculo_id,
        }
        if dados.get("somente_vazio") is True:
            corpo["somente_vazio"] = True
        if dados.get("processo_lp_id") not in (None, ""):
            corpo["processo_lp_id"] = dados.get("processo_lp_id")
        resultado = associar_vinculo_processo_lp_bff_service(corpo)
        if resultado.get("status") == "success":
            mensagem = resultado.get("message") or "Vínculo associado ao processo."
            if recarregar:
                flash(mensagem, "success")
            return jsonify({
                "status": "success",
                "message": mensagem,
                "vinculo_id": resultado.get("vinculo_id") or vinculo_id,
                "reload": recarregar,
            })
        mensagem = resultado.get("message") or "Erro ao associar o vínculo."
        http_status = resultado.get("http_status") or 400
        return _erro_associar(mensagem, http_status)
    except Exception:
        return _erro_associar("Erro ao associar o vínculo.", 500)


@sistema_de_licenca_premio_blueprint.route("/calcular_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def calcular_vinculo():
    """Calcula quinquênios e marca LP usufruídas de um único vínculo."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    vinculo_id = dados.get("vinculo_id")
    processo = str(dados.get("processo") or "").strip()
    afastamentos_confirmados = dados.get("afastamentos_confirmados")
    lp_confirmadas = dados.get("lp_confirmadas")
    if not isinstance(afastamentos_confirmados, list):
        afastamentos_confirmados = []
    if not isinstance(lp_confirmadas, list):
        lp_confirmadas = []
    if "averbacoes_ids" not in dados or dados.get("averbacoes_ids") is None:
        averbacoes_ids = None
    elif isinstance(dados.get("averbacoes_ids"), list):
        averbacoes_ids = dados.get("averbacoes_ids")
    else:
        averbacoes_ids = []
    usuario_id = usuario_id_da_sessao()
    if vinculo_id in (None, "", 0):
        return jsonify({
            "status": "error",
            "message": "Selecione um vínculo.",
        }), 400
    if not usuario_id:
        return jsonify({
            "status": "error",
            "message": "Usuário não identificado.",
        }), 400
    try:
        resultado = calcular_vinculo_lp_service(
            vinculo_id,
            usuario_id,
            afastamentos_confirmados=afastamentos_confirmados,
            lp_confirmadas=lp_confirmadas,
            averbacoes_ids=averbacoes_ids,
            processo=processo,
            processo_lp_id=dados.get("processo_lp_id"),
        )
        if resultado.get("status") == "success":
            flash(resultado.get("message") or "Cálculo atualizado para este servidor.", "success")
            return jsonify({
                "status": "success",
                "message": resultado.get("message"),
                "reload": True,
            })
        mensagem = resultado.get("message") or "Erro ao calcular o vínculo."
        http_status = resultado.get("http_status") or 400
        if http_status == 409:
            flash(mensagem, "error")
            return jsonify({
                "status": "error",
                "message": mensagem,
                "reload": True,
            }), http_status
        return jsonify({"status": "error", "message": mensagem}), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao calcular o vínculo.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/preview_despacho", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def preview_despacho():
    """Monta o HTML do despacho SUPLIC para o analista conferir/editar. Não chama o SEI."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    vinculo_id = dados.get("vinculo_id")
    if vinculo_id in (None, "", 0):
        return jsonify({
            "status": "error",
            "message": "Selecione um vínculo.",
        }), 400

    processo = str(dados.get("processo") or "").strip()
    if not processo:
        return jsonify({
            "status": "error",
            "message": "Processo não informado.",
        }), 400

    template_pedido = str(dados.get("template_id") or "").strip()
    if template_pedido in IDS_RECUSADOS_DESPACHO:
        return jsonify({
            "status": "error",
            "message": MENSAGEM_MODELO_DESPACHO_INDISPONIVEL,
        }), 400

    try:
        (
            template_id,
            inicio_gozo,
            usar_gozo_do_processo,
            meses_modal,
            priorizar_modal,
        ) = resolver_template_preview_despacho(dados)
        nome_analista = (session.get("servidor") or {}).get("nome")
        conteudo_secoes = montar_conteudo_secoes_despacho_suplic(
            vinculo_id,
            nome_analista=nome_analista,
            template_id=template_id,
            evento_requerimento=str(dados.get("evento_requerimento") or "").strip() or None,
            evento_ficha=str(dados.get("evento_ficha") or "").strip() or None,
            evento_concessorio=str(
                dados.get("evento_concessorio")
                or dados.get("evento_despacho_concessorio")
                or ""
            ).strip() or None,
            processo=processo,
            inicio_gozo=inicio_gozo,
            usar_gozo_do_processo=usar_gozo_do_processo,
            meses_modal=meses_modal,
            priorizar_modal=priorizar_modal,
        )
        return jsonify({
            "status": "success",
            "conteudo_secoes": conteudo_secoes,
            "template_id": template_id,
        })
    except MontagemDespachoSuplicError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except (ValueError, RuntimeError) as error:
        mensagem = str(error) or "Erro ao buscar dados do servidor para montar o despacho."
        return jsonify({"status": "error", "message": mensagem}), 400
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao montar o preview do despacho.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/salvar_dados_despacho", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def salvar_dados_despacho():
    """Proxy BFF: monta HTML (ou usa o editado), grava dados do modal e inclui despacho no SEI. Flash + reload só no sucesso."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    vinculo_id = dados.get("vinculo_id")
    if vinculo_id in (None, "", 0):
        return jsonify({
            "status": "error",
            "message": "Selecione um vínculo.",
        }), 400

    template_pedido = str(dados.get("template_id") or "").strip()
    if template_pedido in IDS_RECUSADOS_DESPACHO:
        return jsonify({
            "status": "error",
            "message": MENSAGEM_MODELO_DESPACHO_INDISPONIVEL,
        }), 400

    evento_requerimento = (dados.get("evento_requerimento") or "").strip()
    if template_pedido != ID_PERDA_OBJETO and not evento_requerimento:
        return jsonify({
            "status": "error",
            "message": "Selecione ou informe o documento de requerimento.",
        }), 400

    evento_ficha = str(dados.get("evento_ficha") or "").strip() or None

    try:
        (
            template_id,
            inicio_gozo,
            usar_gozo_do_processo,
            meses_modal,
            priorizar_modal,
        ) = resolver_template_preview_despacho(dados)
        dados["template_id"] = template_id
        secoes_editadas = conteudo_secoes_editado_ou_none(dados.get("conteudo_secoes"))
        if template_id == ID_PERDA_OBJETO and secoes_editadas is None:
            return jsonify({
                "status": "error",
                "message": "Revise o endereçamento e o corpo do despacho antes de incluir no SEI.",
            }), 400
        if secoes_editadas is not None:
            dados["conteudo_secoes"] = secoes_editadas
        else:
            nome_analista = (session.get("servidor") or {}).get("nome")
            dados["conteudo_secoes"] = montar_conteudo_secoes_despacho_suplic(
                vinculo_id,
                nome_analista=nome_analista,
                template_id=template_id,
                evento_requerimento=evento_requerimento,
                evento_ficha=evento_ficha,
                evento_concessorio=str(
                    dados.get("evento_concessorio")
                    or dados.get("evento_despacho_concessorio")
                    or ""
                ).strip() or None,
                processo=str(dados.get("processo") or "").strip() or None,
                inicio_gozo=inicio_gozo,
                usar_gozo_do_processo=usar_gozo_do_processo,
                meses_modal=meses_modal,
                priorizar_modal=priorizar_modal,
            )
    except MontagemDespachoSuplicError as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except (ValueError, RuntimeError) as error:
        mensagem = str(error) or "Erro ao buscar dados do servidor para montar o despacho."
        return jsonify({"status": "error", "message": mensagem}), 400

    try:
        resultado = salvar_dados_despacho_lp_service(dados)
        if resultado.get("code"):
            return _responder_flash_despacho(resultado, "Erro ao gerar o despacho.")
        if resultado.get("status") == "success":
            mensagem_base = resultado.get("message") or "Despacho gerado e incluído no SEI com sucesso."
            flash(
                _mensagem_flash_com_link(mensagem_base, resultado.get("link_documento")),
                "success",
            )
            return jsonify({"status": "success", "message": mensagem_base, "reload": True})

        mensagem = resultado.get("message") or "Erro ao gerar o despacho."
        http_status = resultado.get("http_status") or 400
        return jsonify({
            "status": "error",
            "message": mensagem,
            "code": resultado.get("code"),
        }), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao gerar o despacho.",
        }), 500


def _negar_bloco_assinatura_despacho():
    if acesso_acoes_despacho_suplic_lp() or acesso_despachos_concessorios_lp():
        return None
    return jsonify({
        "status": "error",
        "message": "O usuário não possui permissão para o bloco de assinatura do despacho.",
    }), 403


@sistema_de_licenca_premio_blueprint.route("/blocos_assinatura_despacho", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def blocos_assinatura_despacho():
    """BFF: lista os blocos do cargo. O Portal não chama sei_api."""
    negado = _negar_bloco_assinatura_despacho()
    if negado:
        return negado
    dados = request.get_json(silent=True) or {}
    try:
        resultado = listar_blocos_assinatura_despacho_bff_service(dados)
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Não foi possível consultar os blocos.",
            "code": "consulta_falhou",
        }), 502
    return _json_bff_lp(resultado, "Não foi possível consultar os blocos.")


@sistema_de_licenca_premio_blueprint.route(
    "/incluir_despacho_concessorio_bloco",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def incluir_despacho_concessorio_bloco():
    """BFF: inclui no bloco o despacho já gravado. Não gera outro documento."""
    negado = _negar_bloco_assinatura_despacho()
    if negado:
        return negado
    dados = request.get_json(silent=True) or {}
    try:
        resultado = incluir_despacho_concessorio_bloco_bff_service(dados)
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Não foi possível incluir o despacho no bloco.",
        }), 502
    return _responder_flash_despacho(resultado, "Não foi possível incluir o despacho no bloco.")


@sistema_de_licenca_premio_blueprint.route("/recomendar_template_despacho", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def recomendar_template_despacho():
    """Proxy BFF: recomenda o modelo de despacho SUPLIC. Sem SOAP."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    try:
        resultado = recomendar_template_despacho_lp_bff_service(dados)
        http_status = resultado.pop("http_status", None)
        if http_status is None:
            http_status = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao recomendar o modelo do despacho.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/validar_evento_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def validar_evento_documento():
    """Proxy BFF: valida evento SEI no processo (feedback inline no modal, sem flash)."""
    if not (acesso_acoes_despacho_suplic_lp() or acesso_acoes_gemos_lp()):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    evento = (dados.get("evento") or "").strip()
    exigir_mesmo_processo = dados.get("exigir_mesmo_processo")
    if not isinstance(exigir_mesmo_processo, bool):
        exigir_mesmo_processo = True

    try:
        resultado = validar_evento_documento_lp_service(
            processo,
            evento,
            exigir_mesmo_processo=exigir_mesmo_processo,
        )
        status_code = 200 if resultado.get("status") == "success" else 500
        return jsonify(resultado), status_code
    except Exception:
        return jsonify({
            "status": "error",
            "valido": False,
            "message": "Erro ao validar número do documento no SEI.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/listar_documentos_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def listar_documentos_processo():
    """Proxy BFF: lista documentos do processo no SEI para os selects do modal (sem flash)."""
    if not (acesso_acoes_despacho_suplic_lp() or acesso_acoes_gemos_lp()):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()

    try:
        resultado = listar_documentos_processo_lp_service(processo)
        status_code = 200 if resultado.get("status") == "success" else (
            resultado.get("http_status") or 500
        )
        return jsonify(resultado), status_code
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao listar documentos do processo no SEI.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/detalhar_documentos_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def detalhar_documentos_processo():
    """Proxy BFF: enriquece um lote de documentos do processo no SEI (sem flash)."""
    if not (acesso_acoes_despacho_suplic_lp() or acesso_acoes_gemos_lp()):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    documentos = dados.get("documentos")
    if not isinstance(documentos, list):
        documentos = []

    try:
        resultado = detalhar_documentos_processo_lp_service(
            processo,
            documentos,
        )
        status_code = 200 if resultado.get("status") == "success" else (
            resultado.get("http_status") or 500
        )
        return jsonify(resultado), status_code
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao detalhar documentos do processo no SEI.",
        }), 500


def _resposta_documento_orfao_bff(resultado: dict):
    """Órfão: sem flash/reload — o front abre o modal (incluir outro ou escolher existente)."""
    mensagem = (
        resultado.get("message")
        or (
            "Documento não encontrado no SEI. Inclua outro ou escolha um documento "
            "já existente no processo."
        )
    )
    return jsonify({
        "status": "error",
        "code": resultado.get("code") or "DOCUMENTO_ORFAO",
        "documento_nao_encontrado": True,
        "message": mensagem,
        "reload": False,
    }), 404


@sistema_de_licenca_premio_blueprint.route("/verificar_encaminhar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def verificar_encaminhar_processo():
    """Proxy BFF: verifica assinatura do despacho SUPLIC antes do encaminhamento. Flash + reload."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    if not processo:
        mensagem = "Número do processo não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400

    try:
        resultado = verificar_encaminhar_processo_lp_service(
            processo,
            dados.get("processo_lp_id"),
        )
        if resultado.get("documento_nao_encontrado") or resultado.get("code") == "DOCUMENTO_ORFAO":
            return _resposta_documento_orfao_bff(resultado)
        if resultado.get("status") != "success":
            mensagem = resultado.get("message") or "Erro ao verificar encaminhamento."
            flash(mensagem, "error")
            http_status = resultado.get("http_status") or 400
            return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status

        if resultado.get("travado"):
            mensagem = resultado.get("message") or "O processo não foi encaminhado."
            flash(_mensagem_flash_com_links(mensagem, resultado.get("links")), "warning")
            return jsonify({"status": "success", "message": mensagem, "reload": True})

        link = resultado.get("link") or ""
        if resultado.get("encaminhado"):
            siglas = resultado.get("unidades_destino") or []
            if siglas:
                mensagem = (
                    "Processo encaminhado para "
                    + " e ".join(str(sigla) for sigla in siglas)
                    + " com sucesso."
                )
            else:
                mensagem = "Processo encaminhado com sucesso."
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
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def get_link_processo():
    """Proxy BFF: obtém LinkAcesso do processo via API SGDP (LP). Em erro, grava flash."""
    dados = request.get_json(silent=True) or {}
    inline = bool(dados.get("inline"))
    processo = (dados.get("processo") or "").strip()

    def _erro_link_processo(mensagem: str, http_status: int):
        if inline:
            return jsonify({"status": "error", "message": mensagem}), http_status
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status

    if not processo:
        return _erro_link_processo("Número do processo não informado.", 400)

    try:
        resultado = get_link_processo_lp_service(processo)
        if resultado.get("status") == "success" and resultado.get("link"):
            return jsonify({"status": "success", "link": resultado["link"]})

        mensagem = resultado.get("message") or "Link do processo não encontrado."
        http_status = resultado.get("http_status") or 404
        return _erro_link_processo(mensagem, http_status)
    except Exception:
        return _erro_link_processo("Erro ao recuperar o link do processo.", 500)


@sistema_de_licenca_premio_blueprint.route("/get_link_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def get_link_documento():
    """Proxy BFF: obtém LinkAcesso do documento via API SGDP (LP). Em erro, grava flash."""
    if not (
        acesso_acoes_despacho_suplic_lp()
        or acesso_acoes_gemos_lp()
        or acesso_despachos_concessorios_lp()
    ):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    inline = bool(dados.get("inline"))
    protocolo_documento = (dados.get("protocolo_documento") or "").strip()
    processo = (dados.get("processo") or "").strip()

    def _erro_link_documento(mensagem: str, http_status: int):
        if inline:
            return jsonify({"status": "error", "message": mensagem}), http_status
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status

    if not protocolo_documento:
        return _erro_link_documento("Protocolo do documento não informado.", 400)

    try:
        resultado = get_link_documento_lp_service(
            protocolo_documento,
            processo=processo or None,
        )
        if resultado.get("status") == "success" and resultado.get("link"):
            return jsonify({"status": "success", "link": resultado["link"]})

        if resultado.get("documento_nao_encontrado") or resultado.get("code") == "DOCUMENTO_ORFAO":
            return _resposta_documento_orfao_bff(resultado)

        mensagem = resultado.get("message") or "Link do documento não encontrado."
        http_status = resultado.get("http_status") or 404
        return _erro_link_documento(mensagem, http_status)
    except Exception:
        return _erro_link_documento("Erro ao recuperar o link do documento.", 500)


@sistema_de_licenca_premio_blueprint.route("/limpar_evento_despacho_etapa", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def limpar_evento_despacho_etapa():
    """Proxy BFF: limpa chave de despacho da etapa (órfão). Flash + reload."""
    if not (acesso_acoes_despacho_suplic_lp() or acesso_acoes_gemos_lp()):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    if not processo:
        mensagem = "Número do processo não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400

    try:
        resultado = limpar_evento_despacho_etapa_lp_service(processo)
        if resultado.get("status") == "success":
            mensagem = (
                resultado.get("message")
                or "Registro do documento removido. Inclua o documento novamente."
            )
            flash(mensagem, "success")
            return jsonify({"status": "success", "message": mensagem, "reload": True})

        mensagem = resultado.get("message") or "Erro ao limpar o registro do documento."
        flash(mensagem, "error")
        http_status = resultado.get("http_status") or 400
        return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status
    except Exception:
        mensagem = "Erro ao limpar o registro do documento."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


@sistema_de_licenca_premio_blueprint.route(
    "/substituir_evento_despacho_etapa",
    methods=["POST"],
)
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def substituir_evento_despacho_etapa():
    """Proxy BFF: religa chave de despacho a documento existente (órfão). Flash + reload."""
    if not (acesso_acoes_despacho_suplic_lp() or acesso_acoes_gemos_lp()):
        return _resposta_acoes_despacho_negada(json_response=True)
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    protocolo_documento = (dados.get("protocolo_documento") or "").strip()
    if not processo:
        mensagem = "Número do processo não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400
    if not protocolo_documento:
        mensagem = "Protocolo do documento não informado."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 400

    try:
        resultado = substituir_evento_despacho_etapa_lp_service(
            processo,
            protocolo_documento,
        )
        if resultado.get("status") == "success":
            mensagem = (
                resultado.get("message")
                or "Documento vinculado à etapa com sucesso."
            )
            flash(mensagem, "success")
            return jsonify({"status": "success", "message": mensagem, "reload": True})

        mensagem = resultado.get("message") or "Erro ao vincular o documento à etapa."
        flash(mensagem, "error")
        http_status = resultado.get("http_status") or 400
        return jsonify({"status": "error", "message": mensagem, "reload": True}), http_status
    except Exception:
        mensagem = "Erro ao vincular o documento à etapa."
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500


def _contador_sync(valor):
    """Inteiro não negativo vindo do navegador para o flash do sync."""
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return 0
    if numero < 0:
        return 0
    return numero


def _contador_popular(valor) -> int:
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return 0
    if numero < 0:
        return 0
    return numero


def _mensagem_fim_popular(payload) -> str:
    """Texto do flash ao terminar o popular da tela de despachos concessórios."""
    concessorio = _contador_popular(payload.get("status_8"))
    analise = _contador_popular(payload.get("status_1"))
    pulados = _contador_popular(payload.get("pulados"))
    ja_na_tabela = _contador_popular(payload.get("ja_na_tabela"))
    erros = _contador_popular(payload.get("erros"))
    return (
        f"Atualização concluída: {concessorio} em despacho concessório, "
        f"{analise} em análise, {pulados} fora de licença prêmio, "
        f"{ja_na_tabela} já na tabela, {erros} com erro."
    )


@sistema_de_licenca_premio_blueprint.route("/popular_processos_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def popular_processos_sei():
    """Proxy de uma etapa do popular de processos de Licença Prêmio da SUPLIC."""
    if not acesso_despachos_concessorios_lp():
        return _resposta_despachos_concessorios_negada(json_response=True)
    payload = request.get_json(silent=True) or {}
    try:
        resultado = popular_processos_sei_lp_bff_service(payload)
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500

    if resultado.get("status") != "success":
        mensagem = resultado.get("message") or "Erro ao atualizar processos do SEI."
        etapa = str(payload.get("etapa") or "").strip()
        if etapa == "processo":
            return jsonify({**resultado, "message": mensagem, "resultado": "erro"}), 200
        flash(mensagem, "error")
        status_code = resultado.get("http_status") or 500
        if status_code < 400:
            status_code = 500
        return jsonify({**resultado, "message": mensagem, "reload": True}), status_code

    etapa = str(payload.get("etapa") or "").strip()
    if etapa != "concluir":
        return jsonify(resultado), 200

    mensagem = _mensagem_fim_popular(payload)
    flash(mensagem, "success")
    return jsonify({**resultado, "message": mensagem, "reload": True}), 200


def _mensagem_fim_sync(payload, resultado, lista_vazia):
    """Texto do flash ao terminar o sync ou quando o SEI não devolve processos."""
    if lista_vazia:
        return resultado.get("message") or "Lista vazia. Nenhuma alteração realizada."

    novos = _contador_sync(payload.get("novos"))
    atualizados = _contador_sync(payload.get("atualizados"))
    concluidos = _contador_sync(resultado.get("concluidos"))
    return (
        f"Sync concluído: {novos} novos, {atualizados} atualizados, "
        f"{concluidos} concluídos."
    )


@sistema_de_licenca_premio_blueprint.route("/sync_processos_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def sync_processos_sei():
    """Proxy de uma etapa do sync read-only de processos SEI da unidade LP."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = sync_processos_sei_lp_service(payload)
    except Exception as error:
        mensagem = str(error)
        flash(mensagem, "error")
        return jsonify({"status": "error", "message": mensagem, "reload": True}), 500

    if resultado.get("status") != "success":
        mensagem = resultado.get("message") or "Erro ao sincronizar processos do SEI."
        flash(mensagem, "error")
        status_code = resultado.get("http_status") or 500
        if status_code < 400:
            status_code = 500
        return jsonify({**resultado, "message": mensagem, "reload": True}), status_code

    etapa = str(payload.get("etapa") or "listar").strip()
    lista_vazia = etapa == "listar" and not (resultado.get("protocolos") or [])
    if etapa != "concluir" and not lista_vazia:
        return jsonify(resultado), 200

    mensagem = _mensagem_fim_sync(payload, resultado, lista_vazia)
    flash(mensagem, "success")
    reconciliacao = resultado.get("reconciliacao") or {}
    tem_relatorio = any(
        reconciliacao.get(chave)
        for chave in ("criados", "reabrir", "fechar")
    )
    if etapa == "concluir" and tem_relatorio:
        return jsonify({**resultado, "message": mensagem}), 200
    return jsonify({**resultado, "message": mensagem, "reload": True}), 200


@sistema_de_licenca_premio_blueprint.route("/aplicar_reconciliacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def aplicar_reconciliacao():
    """Proxy de uma resposta do relatório do sync ou do Reabrir da Consulta."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return jsonify({
            "status": "error",
            "message": "O usuário não possui permissão para reabrir ou fechar o ciclo.",
        }), 403
    payload = request.get_json(silent=True) or {}
    try:
        resultado = aplicar_reconciliacao_lp_bff_service(payload)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500
    if resultado.get("status") != "success":
        status_code = resultado.get("http_status") or 400
        if status_code < 400:
            status_code = 400
        return jsonify(resultado), status_code
    return jsonify(resultado), 200


@sistema_de_licenca_premio_blueprint.route("/voltar_para_correcao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def voltar_para_correcao():
    """Devolve a linha da Consulta ao status Correção."""
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        return jsonify({
            "status": "error",
            "message": "O usuário não possui permissão para voltar o processo para correção.",
        }), 403
    payload = request.get_json(silent=True) or {}
    try:
        resultado = voltar_para_correcao_lp_bff_service(payload)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500
    if resultado.get("status") != "success":
        status_code = resultado.get("http_status") or 400
        if status_code < 400:
            status_code = 400
        return jsonify(resultado), status_code
    flash(resultado.get("message") or "O processo voltou para correção.", "success")
    return jsonify({**resultado, "reload": True}), 200


@sistema_de_licenca_premio_blueprint.route("/preview_pdf_local/arquivo", methods=["GET"])
@login_requerido()
def preview_pdf_local_arquivo():
    """Devolve o PDF de teste (mock) para uso com ``fetch`` na página de pré-visualização."""
    if not possui_acesso_desenvolvedor_lp():
        return resposta_acesso_negado_pdf()

    tamanho = (request.args.get("t") or "m").strip().lower()
    try:
        pdf_bytes = gerar_preview_pdf_local_bytes(tamanho)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    return _responder_pdf_inline(pdf_bytes, "preview_ficha_de_analise.pdf")


@sistema_de_licenca_premio_blueprint.route("/emitir_relatorio_de_modulacao", methods=["POST"])
@login_requerido()
def emitir_relatorio_de_modulacao():
    """Gera o PDF do relatório de modulação a partir da view (preview). Não escreve no SEI."""
    if not acesso_acoes_gemos_lp():
        return resposta_acesso_negado_pdf()

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or "").strip()

    usuario = (session.get("servidor") or {}).get("nome") or ""

    try:
        pdf_bytes = gerar_relatorio_de_modulacao_pdf_bytes(vinculo_id, processo, usuario=usuario)
    except (RuntimeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    return _responder_pdf_inline(pdf_bytes, "relatorio_de_modulacao.pdf")


@sistema_de_licenca_premio_blueprint.route("/enviar_relatorio_de_modulacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def enviar_relatorio_de_modulacao():
    """Gera o PDF do relatório de modulação e inclui no SEI via API SGDP. Flash + reload só no sucesso."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or "").strip()

    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400

    usuario = (session.get("servidor") or {}).get("nome") or ""
    try:
        pdf_bytes = gerar_relatorio_de_modulacao_pdf_bytes(vinculo_id, processo, usuario=usuario)
    except (RuntimeError, ValueError) as error:
        return jsonify({"status": "error", "message": str(error)}), 400
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    conteudo_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    try:
        resultado = enviar_relatorio_de_modulacao_lp_bff_service(
            processo=processo,
            vinculo_id=vinculo_id_int,
            conteudo_pdf=conteudo_pdf,
        )
        if resultado.get("status") == "success":
            mensagem_base = resultado.get("message") or (
                "Relatório de modulação gerado e incluído no SEI com sucesso."
            )
            flash(
                _mensagem_flash_com_link(mensagem_base, resultado.get("link_documento")),
                "success",
            )
            return jsonify({
                "status": "success",
                "message": mensagem_base,
                "reload": True,
            })

        mensagem = resultado.get("message") or "Erro ao enviar o relatório de modulação."
        http_status = resultado.get("http_status") or 400
        return jsonify({"status": "error", "message": mensagem}), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao enviar o relatório de modulação.",
        }), 500


@sistema_de_licenca_premio_blueprint.route("/total_aulas_despacho_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def total_aulas_despacho_gemos():
    """Devolve o total_aulas inteiro e as lotações da view. Não gera PDF e não dá flash."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or "").strip()

    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    modulacao = consultar_modulacao_despacho_gemos(vinculo_id_int, processo)
    if modulacao is None:
        return jsonify({
            "status": "error",
            "message": "Total de aulas indisponível.",
        }), 400
    return jsonify({
        "status": "success",
        "total_aulas": modulacao["total_aulas"],
        "lotacoes": modulacao["lotacoes"],
    })


@sistema_de_licenca_premio_blueprint.route("/preview_despacho_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def preview_despacho_gemos():
    """Monta o HTML do despacho GEMOS para conferir. Não inclui no SEI."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or "").strip()
    modelo = str(payload.get("modelo") or "").strip()
    documento_cre = str(payload.get("documento_cre") or "").strip()
    documento_cre_nome = str(payload.get("documento_cre_nome") or "").strip() or None
    documento_cre_link = str(payload.get("documento_cre_link") or "").strip() or None

    if not modelo_despacho_gemos_valido(modelo):
        return jsonify({"status": "error", "message": "Selecione o modelo do despacho."}), 400
    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    try:
        conteudo_secoes = montar_conteudo_secoes_despacho_gemos(
            vinculo_id_int,
            processo,
            modelo,
            documento_cre=documento_cre,
            documento_cre_nome=documento_cre_nome,
            documento_cre_link=documento_cre_link,
            qtd_aulas=payload.get("qtd_aulas"),
            lotacoes_modulacao=payload.get("lotacoes_modulacao"),
            documento_cre_referencia=payload.get("documento_cre_referencia"),
            documento_unidade=str(payload.get("documento_unidade") or "").strip() or None,
            documento_unidade_link=str(payload.get("documento_unidade_link") or "").strip() or None,
            conclusao_cre=str(payload.get("conclusao_cre") or "").strip() or None,
            periodo_requerimento_informado=payload.get("periodo_requerimento_informado"),
            data_inicial_periodo=str(payload.get("data_inicial_periodo") or "").strip() or None,
            data_final_periodo=str(payload.get("data_final_periodo") or "").strip() or None,
            confirmacao_cre=str(payload.get("confirmacao_cre") or "").strip() or None,
            fundamentos_divergencia_cre=payload.get("fundamentos_divergencia_cre"),
            deficit_municipio=payload.get("deficit_municipio"),
            contratos_temporarios=payload.get("contratos_temporarios"),
            deficit_cre=payload.get("deficit_cre"),
            solucao_absorcao=str(payload.get("solucao_absorcao") or "").strip() or None,
            atribuicoes_servidor=payload.get("atribuicoes_servidor"),
            hipotese_comprometimento=str(payload.get("hipotese_comprometimento") or "").strip() or None,
        )
    except MontagemDespachoGemosError as error:
        flash(str(error), "error")
        return jsonify({
            "status": "error",
            "message": str(error),
            "reload": True,
        }), 400

    return jsonify({"status": "success", "conteudo_secoes": conteudo_secoes})


@sistema_de_licenca_premio_blueprint.route("/enviar_despacho_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def enviar_despacho_gemos():
    """Inclui o despacho GEMOS no SEI com as seções editadas, mesmo vazias."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or "").strip()
    modelo = str(payload.get("modelo") or "").strip()
    conteudo_secoes = normalizar_conteudo_secoes_gemos(payload.get("conteudo_secoes"))

    if not modelo_despacho_gemos_valido(modelo):
        return jsonify({"status": "error", "message": "Modelo de despacho GEMOS inválido."}), 400
    if conteudo_secoes is None:
        return jsonify({"status": "error", "message": "Seções do despacho não informadas."}), 400
    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    try:
        resultado = enviar_despacho_gemos_bff_service(
            processo=processo,
            vinculo_id=vinculo_id_int,
            modelo=modelo,
            conteudo_secoes=conteudo_secoes,
        )
    except Exception:
        return jsonify({"status": "error", "message": "Erro ao enviar o despacho."}), 500

    if resultado.get("status") == "success":
        mensagem_base = resultado.get("message") or "Despacho incluído no SEI com sucesso."
        flash(
            _mensagem_flash_com_link(mensagem_base, resultado.get("link_documento")),
            "success",
        )
        return jsonify({"status": "success", "message": mensagem_base, "reload": True})

    mensagem = resultado.get("message") or "Erro ao enviar o despacho."
    http_status = resultado.get("http_status") or 400
    if resultado.get("evento_despacho_gemos"):
        flash(mensagem, "error")
        return jsonify({
            "status": "error",
            "message": mensagem,
            "reload": True,
            "evento_despacho_gemos": resultado.get("evento_despacho_gemos"),
        }), http_status
    return jsonify({"status": "error", "message": mensagem}), http_status


@sistema_de_licenca_premio_blueprint.route("/link_documento_despacho_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def link_documento_despacho_gemos():
    """LinkAcesso de um evento já gravado, para a citação no despacho GEMOS."""
    if not acesso_acoes_gemos_lp():
        return _resposta_acoes_gemos_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    processo = str(payload.get("processo") or "").strip()
    protocolo = str(payload.get("protocolo_documento") or "").strip()
    vinculo_id = str(payload.get("vinculo_id") or "").strip()

    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400
    if not protocolo:
        return jsonify({"status": "error", "message": "Protocolo do documento não informado."}), 400
    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    try:
        resultado = link_documento_despacho_gemos_bff_service(
            processo=processo,
            vinculo_id=vinculo_id_int,
            protocolo_documento=protocolo,
        )
    except Exception:
        return jsonify({"status": "error", "message": "Erro ao obter o link do documento."}), 500

    if resultado.get("status") == "success" and resultado.get("link"):
        return jsonify({"status": "success", "link": resultado["link"]})

    mensagem = resultado.get("message") or "Link do documento não encontrado."
    http_status = resultado.get("http_status") or 400
    return jsonify({"status": "error", "message": mensagem}), http_status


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


@sistema_de_licenca_premio_blueprint.route("/buscar_servidor_por_termo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_servidor_por_termo():
    """
    Proxy do Portal para a API LP: busca por CPF ou nome (body ``termo``).

    Distinto de ``/buscar_dados_do_servidor`` (que exige ``vinculo_id``).
    """
    payload = request.get_json(silent=True) or {}
    termo = (payload.get("termo") or "").strip()

    if not termo:
        return jsonify({"status": "error", "message": "Termo de busca não informado."}), 400

    buscar_ativos = payload.get("buscar_ativos", True) is not False
    response = buscar_servidor_por_termo_lp_api(termo, buscar_ativos)
    return jsonify(response.json()), response.status_code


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


@sistema_de_licenca_premio_blueprint.route("/buscar_lp_averbacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def buscar_lp_averbacoes():
    """Proxy: averbações LP do vínculo para a página de cálculo."""
    payload = request.get_json(silent=True) or {}
    try:
        resultado = buscar_lp_averbacoes_calculo_service(payload.get("vinculo_id"))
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


def _mensagem_meses_concedidos_ficha(valor) -> str:
    """Vazio e zero são permitidos. Negativo, decimal e texto recusam."""
    if valor in (None, ""):
        return ""
    if isinstance(valor, bool) or isinstance(valor, float):
        return "Meses concedidos inválidos."
    texto = str(valor).strip()
    if not texto:
        return ""
    if not texto.isdigit():
        return "Meses concedidos inválidos."
    return ""


def _mensagem_data_e_tipo_ficha(payload: dict) -> str:
    """Com processo, data e tipo são obrigatórios. Sem processo, só valor inválido recusa."""
    tem_processo = bool(str(payload.get("processo") or payload.get("numero_processo") or "").strip())
    data = str(payload.get("data_inicial_licenca") or "").strip()
    tipo = str(payload.get("tipo") or "").strip().lower()
    if tem_processo and not data and not tipo:
        return "Informe a data inicial do gozo e o tipo (Administrativo ou Judicial)."
    if tem_processo and not data:
        return "Informe a data inicial do gozo."
    if tem_processo and not tipo:
        return "Informe o tipo (Administrativo ou Judicial)."
    if tipo and tipo not in ("administrativo", "judicial"):
        return "Tipo deve ser administrativo ou judicial."
    if not data:
        return ""
    try:
        date.fromisoformat(data[:10])
    except ValueError:
        return "Data inválida."
    return ""


def _recusar_campos_obrigatorios_ficha(payload: dict):
    """Recusa emitir ou enviar quando data, tipo ou meses vêm inválidos."""
    mensagem = _mensagem_data_e_tipo_ficha(payload)
    if not mensagem:
        mensagem = _mensagem_meses_concedidos_ficha(payload.get("qtd_meses_concedido"))
    if not mensagem:
        return None
    return jsonify({"status": "error", "message": mensagem}), 400


def _persistir_campos_ficha(payload: dict):
    """Com processo, grava os campos da ficha na API antes do PDF. Sem processo, não grava."""
    processo = str(payload.get("processo") or payload.get("numero_processo") or "").strip()
    if not processo:
        return None
    resultado = salvar_dados_ficha_lp_bff_service(payload)
    if resultado.get("status") == "success":
        return None
    mensagem = resultado.get("message") or "Erro ao salvar os dados da ficha."
    http_status = resultado.get("http_status") or 400
    return jsonify({"status": "error", "message": mensagem}), http_status


@sistema_de_licenca_premio_blueprint.route("/emitir_ficha_de_analise", methods=["POST"])
@login_requerido()
def emitir_ficha_de_analise():
    """Gera o PDF da ficha de análise consultando afastamentos, averbações e quinquênios via API."""
    if not acesso_acoes_despacho_suplic_lp():
        return resposta_acesso_negado_pdf()

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()

    # Injeta nome do analista a partir da sessão
    payload["analista_nome"] = (session.get("servidor") or {}).get("nome") or ""

    recusa = _recusar_campos_obrigatorios_ficha(payload)
    if recusa:
        return recusa

    erro_salvar = _persistir_campos_ficha(payload)
    if erro_salvar:
        return erro_salvar

    try:
        pdf_bytes = gerar_ficha_de_analise_pdf_bytes(payload, vinculo_id)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    return _responder_pdf_inline(pdf_bytes, "ficha_de_analise.pdf")


@sistema_de_licenca_premio_blueprint.route("/enviar_ficha_de_analise", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def enviar_ficha_de_analise():
    """Gera o PDF da ficha e inclui no SEI via API SGDP. Flash + reload só no sucesso."""
    if not acesso_acoes_despacho_suplic_lp():
        return _resposta_acoes_ficha_negada(json_response=True)

    payload = request.get_json(silent=True) or {}
    vinculo_id = str(payload.get("vinculo_id") or "").strip()
    processo = str(payload.get("processo") or payload.get("numero_processo") or "").strip()

    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400
    if not processo:
        return jsonify({"status": "error", "message": "Processo não informado."}), 400

    payload["analista_nome"] = (session.get("servidor") or {}).get("nome") or ""
    payload.setdefault("numero_processo", processo)

    recusa = _recusar_campos_obrigatorios_ficha(payload)
    if recusa:
        return recusa

    erro_salvar = _persistir_campos_ficha(payload)
    if erro_salvar:
        return erro_salvar

    try:
        pdf_bytes = gerar_ficha_de_analise_pdf_bytes(payload, vinculo_id)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500

    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Vínculo inválido."}), 400

    conteudo_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    try:
        resultado = enviar_ficha_de_analise_lp_bff_service(
            processo=processo,
            vinculo_id=vinculo_id_int,
            conteudo_pdf=conteudo_pdf,
            processo_lp_id=payload.get("processo_lp_id"),
            substituir=payload.get("substituir") is True,
        )
        if resultado.get("status") == "success":
            mensagem_base = resultado.get("message") or (
                "Ficha de análise gerada e incluída no SEI."
            )
            flash(
                _mensagem_flash_com_link(mensagem_base, resultado.get("link_documento")),
                "success",
            )
            return jsonify({
                "status": "success",
                "message": mensagem_base,
                "reload": True,
            })

        mensagem = resultado.get("message") or "Erro ao enviar a ficha de análise."
        http_status = resultado.get("http_status") or 400
        return jsonify({"status": "error", "message": mensagem}), http_status
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Erro ao enviar a ficha de análise.",
        }), 500


def _responder_debug_sandbox_mutacao(resultado, mensagem_sucesso: str):
    if isinstance(resultado, tuple):
        body, status_code = resultado
    else:
        body, status_code = resultado, 200
    if not isinstance(body, dict):
        body = {"status": "error", "message": "Resposta invalida."}
        status_code = 500
    if body.get("status") == "success":
        flash(body.get("message") or mensagem_sucesso, "success")
    else:
        flash(body.get("message") or "Erro no sandbox LP.", "error")
    return jsonify({**body, "reload": True}), status_code


@sistema_de_licenca_premio_blueprint.route("/debug_sandbox", methods=["GET"])
@login_requerido()
def debug_sandbox():
    """Estado do sandbox de debug LP."""
    resultado = buscar_debug_sandbox_lp_bff(request.args.get("processo"))
    if isinstance(resultado, tuple):
        body, status_code = resultado
        return jsonify(body), status_code
    return jsonify(resultado)


@sistema_de_licenca_premio_blueprint.route("/debug_sandbox/perfil", methods=["POST"])
@login_requerido()
def debug_sandbox_perfil():
    """Atualiza o perfil LP do usuario 124."""
    payload = request.get_json(silent=True) or {}
    resultado = atualizar_perfil_debug_sandbox_lp_bff(payload.get("nivel_acesso_id"))
    return _responder_debug_sandbox_mutacao(resultado, "Perfil LP atualizado.")


@sistema_de_licenca_premio_blueprint.route("/debug_sandbox/processo", methods=["POST"])
@login_requerido()
def debug_sandbox_processo():
    """Atualiza status e/ou eventos_json do processo canario."""
    payload = request.get_json(silent=True) or {}
    resultado = atualizar_processo_debug_sandbox_lp_bff(
        status_id=payload.get("status_id"),
        eventos_json=payload.get("eventos_json"),
        processo=payload.get("processo"),
    )
    return _responder_debug_sandbox_mutacao(resultado, "Processo teste atualizado.")


@sistema_de_licenca_premio_blueprint.route("/debug_sandbox/erro_json", methods=["POST"])
@login_requerido()
def debug_sandbox_erro_json():
    """Flash de JSON invalido no editor, sem gravar no banco."""
    if not pode_usar_debug_sandbox_lp():
        return jsonify({"status": "error", "message": "Acesso negado.", "reload": True}), 403
    flash("JSON inválido. Nada foi gravado.", "error")
    return jsonify({"status": "error", "message": "JSON inválido.", "reload": True})


# Registra rotas de ocorrências (GEVAN/GEFOP) no blueprint acima
from app.routes.sistema_de_licenca_premio import ocorrencias_lp  # noqa: F401

def _resposta_lancar_comunicar_negada(json_response: bool):
    mensagem = "O usuário não possui permissão para Lançar e Comunicar."
    if json_response:
        return jsonify({"status": "error", "message": mensagem}), 403
    flash(mensagem, "error")
    return redirect(url_for("home_page.home"))


@sistema_de_licenca_premio_blueprint.route("/automacoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def automacoes_page():
    """Página Lançar e Comunicar: GEFOP (7), SGDP (10) e Desenvolvedor (11)."""
    if not acesso_card_lancar_comunicar_lp():
        return _resposta_lancar_comunicar_negada(json_response=request.method == "POST")

    if request.method == "POST":
        dados = request.json
        acao = dados["acao"]

        if acao == "DESPACHO":
            ids = dados["ids"]
            bloco = dados["bloco"]
            response = incluir_despachos_e_prints(ids, bloco)
            return response

        if acao == "ENCAMINHAMENTO":
            ids = dados["ids"]
            response = verificar_assinaturas_e_encaminhar(ids)
            return response
        
        else:
            processos = dados.get("processos", [])
            
            if not processos:
                return jsonify({"status": "error", "message": "Nenhum dado enviado para lançamento no RHNet."}), 400
                
            try:

                processos_validos = []

                for processo in processos:
                    response = buscar_quinquenios_calculo_service(processo.get("vinculo_id"))
                    processo["quinquenios"] = response.get("data")

                    response = buscar_conflitos_afastamentos_service(processo)

                    if response.get("message") != "Sem Conflito":
                        data = response.get("data")
                        num_processo = processo.get("processo")

                        if response.get("message") == "Conflito afastamento!":
                            alerta = (
                                f"O período de gozo da licença prêmio conflita com o período de duração de um afastamento: "
                                f"{data.get('tipo_de_ocorrencia')}. Com duração de {data.get('data_de_inicio')} a {data.get('data_de_termino')}."
                            )
                        elif response.get("message") == "Conflito férias!":
                            tipo_ferias = "concedidas" if data.get("status") == "Concluído" else "solicitadas"
                            alerta = (
                                f"O período de gozo da licença prêmio conflita com o período de duração de férias {tipo_ferias}, "
                                f"com duração de {data.get('inicio_gozo')} a {data.get('fim_gozo')}."
                            )

                        elif "Erro" in response.get("message"):
                            alerta = response.get("message")

                        flash(f"Processo {num_processo} não lançado: {alerta}", "warning")

                        atualizar_registro_mensagem_de_conflito_service(processo.get("id"), alerta)

                        continue

                    processos_validos.append(processo)

                num_sucessos = incluir_licenca_premio_rhnet(processos_validos) if processos_validos else 0
                return jsonify({
                    "status": "success", 
                    "message": f"{num_sucessos} solicitação(ões) de Licença-Prêmio processada(s) com sucesso!"
                })
            
            except Exception as e:
                return jsonify({"status": "error", "message": f"Erro ao lançar no RHNet: {str(e)}"}), 500

    response = buscar_registros_automaçoes()

    if response["status"] != "success":
        flash(response["message"], response["status"])
        return redirect(url_for('home_page.home'))

    processos = response["processos"]

    return render_template("sistema_de_licenca_premio/automacoes_sgdp/automacoes_sgdp.html", processos=processos)

@sistema_de_licenca_premio_blueprint.route("/inserir_sei_documento_indeferido", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def inserir_sei_documento_indeferido():
    if request.method == "POST":
        request_json = request.get_json()
        nro_processo = request_json.get("nro_processo")
        modelo = request_json.get("modelo")
        interessado = request_json.get("interessado")
        interessado_corpo = request_json.get("interessado_corpo")
        id_requerimento = request_json.get("id_requerimento")

        if not nro_processo or not modelo or not interessado or not id_requerimento:
            return {"status": "error", "message": "Dados enviados para a requisição inválidos ou insuficientes.", "data": ""}, 422

        response = inserir_sei_documento_indeferido_service(nro_processo=nro_processo, modelo=modelo, interessado=interessado, interessado_corpo=interessado_corpo, id_requerimento=id_requerimento)
        if response.get("status") == "success":
            return response, 200
        return response, 500
    else:
        return {"status": "error", "message": "Apenas requisições \"POST\" são permitidas para essa requisição.", "data": ""}, 405


@sistema_de_licenca_premio_blueprint.route("/read_detalhes_requerimento_indefericao_doc", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def read_detalhes_requerimento_indefericao_doc():
    if request.method == "GET":
        request_data = request.args
        nro_processo = request_data.get("nro_processo")
        id_requerimento = request_data.get("id_requerimento")

        if not nro_processo:
            return {"status": "error", "message": "Dados enviados para a requisição inválidos ou insuficientes.", "data": ""}, 422

        response = read_detalhes_requerimento_indefericao_doc_service(id_requerimento=id_requerimento, nro_processo=nro_processo)
        if response.get("status") == "success":
            return response, 200
        return response, 500
    else:
        return {"status": "error", "message": "Apenas requisições \"GET\" são permitidas para essa requisição.", "data": ""}, 405


@sistema_de_licenca_premio_blueprint.route("/analise_sgdp_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def analise_sgdp_page():
    detalhes_requerimento = Detalhes_requerimento()
    encaminhar_docs_bloco = Encaminhar_documentos_bloco()
    configs_blocos_assinaturas = Configs_blocos_assinaturas()
    finaliza_blocos_assinaturas = Finaliza_blocos_assinaturas()

    if request.method == "GET":
        request_data = request.args
        pagina_requerimentos = request_data.get("pagina_requerimentos", 1)
        filtros_query = list(request_data.keys()) if request_data else ["status-Despacho Concessório"]
        nro_processo = request_data.get("input-nro_processo-filtro", "").strip()
        filtro_config_administrativo = request_data.get("filtro_config_administrativo", 0);
        filtro_config_professor = request_data.get("filtro_config_professor", 0)

        response = lista_filtros_requerimentos_lp_service()
        if response.get("status") != "success":
            flash(response.get("message"), response.get("status"))
            return redirect(url_for("home_page.home"))
        lista_filtros = response.get("data")

        response = lista_requerimentos_analise_sgdp_service(pagina_requerimentos=pagina_requerimentos, filtros_query=filtros_query, nro_processo=nro_processo)
        if response.get("status") != "success":
            flash(response.get("message"), response.get("status"))
            return redirect(url_for("home_page.home"))
        response = response.get("data")
        paginas_totais = response.get("paginas_totais")
        pagina_atual = response.get("pagina")
        lista_requerimentos = response.get("requerimentos")

        response = listar_blocos_assinaturas_service()
        if response.get("status") != "success":
            flash(response.get("message"), response.get("status"))
            return redirect(url_for("home_page.home"))
        lista_blocos_assinaturas = response.get("data")
        for ui, _ in enumerate(lista_blocos_assinaturas["blocos_origem"]):
            lista_blocos_assinaturas["blocos_origem"][ui]["rotulo_opcao"] = lista_blocos_assinaturas["blocos_origem"][ui]["rotulo_opcao"].replace("(Disponibilizado) ", "")
        for ui, _ in enumerate(lista_blocos_assinaturas["blocos_destino"]):
            lista_blocos_assinaturas["blocos_destino"][ui]["rotulo_opcao"] = lista_blocos_assinaturas["blocos_destino"][ui]["rotulo_opcao"].replace("(Disponibilizado) ", "")

        filtros_ativos = [re.sub(r"^.*?-", "", item) for item in filtros_query]
        status_filtro_ativo = any(item.startswith("status-") for item in filtros_query)
        atribuicao_filtro_ativo = any(item.startswith("atribuidos-") for item in filtros_query)
        coord_reg_filtro_ativo = any(item.startswith("coordenacao-") for item in filtros_query)
        cargo_filtro_ativo = any(item.startswith("cargos-") for item in filtros_query)

        return render_template("sistema_de_licenca_premio/home/analise_sgdp_pagina.html",
            paginas_totais=paginas_totais,
            pagina_atual=pagina_atual,
            lista_requerimentos=lista_requerimentos,
            detalhes_requerimento=detalhes_requerimento,
            encaminhar_docs_bloco=encaminhar_docs_bloco,
            lista_filtros=lista_filtros,
            filtros_ativos=filtros_ativos,
            nro_processo=nro_processo,
            lista_blocos_assinaturas=lista_blocos_assinaturas,
            status_filtro_ativo=status_filtro_ativo,
            atribuicao_filtro_ativo=atribuicao_filtro_ativo,
            coord_reg_filtro_ativo=coord_reg_filtro_ativo,
            cargo_filtro_ativo=cargo_filtro_ativo,
            configs_blocos_assinaturas=configs_blocos_assinaturas,
            filtro_config_administrativo=filtro_config_administrativo,
            filtro_config_professor=filtro_config_professor,
            finaliza_blocos_assinaturas=finaliza_blocos_assinaturas,
            hide_btn_voltar=True
        )

    elif request.method == "POST":
        filtros_args = json.loads(request.form.get("filtros_args"))

        if detalhes_requerimento.validate_on_submit():
            del detalhes_requerimento.data["csrf_token"]

            response = analise_sgdp_editar_detalhes_service(detalhes_requerimento_data=detalhes_requerimento.data)
            flash(response.get("message"), response.get("status"))

        elif encaminhar_docs_bloco.validate_on_submit():
            del encaminhar_docs_bloco.data["csrf_token"]

            response = encaminhar_docs_blocos_service(encaminhar_docs_bloco_data=encaminhar_docs_bloco.data)
            flash(response.get("message"), response.get("status"))

        else:
            flash("Um ou mais campos preenchidos incorretamente ou inválidos, tente novamente.", "error")
        return redirect(url_for("sistema_de_licenca_premio.analise_sgdp_page", **filtros_args))
    else:
        return {"status": "error", "message": "Apenas requisições \"GET\" ou \"POST\" são permitidas para essa requisição.", "data": ""}, 405


@sistema_de_licenca_premio_blueprint.route("/read_analise_sgdp_detalhes", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def read_analise_sgdp_detalhes():
    if request.method == "GET":
        request_data = request.args
        nro_processo_servidor = request_data.get("nro_processo_servidor")
        vinculo_servidor = request_data.get("vinculo_servidor")
        processo_lp_id = request_data.get("processo_lp_id")

        if not processo_lp_id and (not nro_processo_servidor or not vinculo_servidor):
            return {"status": "error", "message": "Dados enviados para a requisição inválidos ou insuficientes.", "data": ""}, 422

        response = read_analise_sgdp_detalhes_service(
            nro_processo_servidor=nro_processo_servidor,
            vinculo_servidor=vinculo_servidor,
            processo_lp_id=processo_lp_id,
        )

        if response.get("status") == "success":
            return response, 200
        return response, 500
    else:
        return {"status": "error", "message": "Apenas requisições \"POST\" são permitidas para essa requisição.", "data": ""}, 405


@sistema_de_licenca_premio_blueprint.route("/retornar_ficha_analise", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def retornar_ficha_analise():
    if request.method == "POST":
        filtros_args = json.loads(request.form.get("filtros_args"))
        status_requerimento = request.form.get("status_requerimento")
        nro_processo = request.form.get("nro_processo")
        id_requerimento = request.form.get("id_requerimento")

        if not status_requerimento:
            return {"status": "error", "message": "Dados enviados para a requisição inválidos ou insuficientes.", "data": ""}, 422

        response = retornar_ficha_analise_service(id_requerimento=id_requerimento, nro_processo=nro_processo, status_requerimento=status_requerimento)
        flash(response.get("message"), response.get("status"))
        return redirect(url_for("sistema_de_licenca_premio.analise_sgdp_page", **filtros_args))

    else:
        return {"status": "error", "message": "Apenas requisições \"POST\" são permitidas para essa requisição.", "data": ""}, 405


@sistema_de_licenca_premio_blueprint.route("/tramitar_sgdp", methods=["POST", "GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def tramitar_sgdp():
    if request.method == "GET":
        request_data = request.args
        bloco_assinatura = request_data.get("bloco_assinatura")

        if not bloco_assinatura:
            return {"status": "error", "message": "Dados enviados para a requisição inválidos ou insuficientes.", "data": ""}, 422

        response = checar_assinaturas_bloco_service(bloco_assinatura=bloco_assinatura)

    if request.method == "POST":
        request_data = request.json
        bloco_assinatura = request_data.get("bloco_assinatura")

        response = tramitar_documentos_bloco_service(bloco_assinatura=bloco_assinatura)

    if response.get("status") != "success":
        return response, 500
    return response, 200


@sistema_de_licenca_premio_blueprint.route("/editar_detalhes_consulta", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def editar_detalhes_consulta():
    if not acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC):
        flash("O usuário não possui permissão para editar os detalhes do processo.", "error")
        return redirect(url_for("sistema_de_licenca_premio.consulta_processo"))
    if request.method == "POST":
        detalhes_requerimento = Detalhes_requerimento_consulta()

        if detalhes_requerimento.validate_on_submit():
            del detalhes_requerimento.data["csrf_token"]

            response = editar_detalhes_consulta_service(detalhes_requerimento_data=detalhes_requerimento.data)
            flash(response.get("message"), response.get("status"))
            return redirect(url_for("sistema_de_licenca_premio.consulta_processo"))

    if response.get("status") != "success":
        return response, 500
    return response, 200
