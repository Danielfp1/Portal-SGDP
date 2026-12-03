# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import tempfile
import threading

# Imports de terceiros
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from flask import Blueprint, flash, redirect, request, url_for, render_template, jsonify, current_app, session, send_file
from werkzeug.utils import secure_filename

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.services.sistema_de_relatorio_de_faltas.sistema_de_relatorio_de_faltas import (
    executar_atualizacao_background,
    obter_dados_dashboard_faltas_service,
    obter_status_job,
    registrar_job_atualizacao,
    solicitar_cancelamento_job,
    gerar_excel_dashboard_faltas_service
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_relatorio_de_faltas_blueprint = Blueprint("sistema_de_relatorio_de_faltas", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

def modulacao_esta_ativa(modulacao: dict, hoje: date) -> bool:
    data_fim = _para_date(modulacao.get("data_fim"))
    data_retirada = _para_date(modulacao.get("data_retirada"))

    fim_valido = data_fim is None or data_fim > hoje
    retirada_valida = data_retirada is None or data_retirada > hoje
    return fim_valido and retirada_valida

def _para_date(valor) -> date | None:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        try:
            # Converte o formato da session do Flask: 'Tue, 19 May 2026 00:00:00 GMT'
            return parsedate_to_datetime(valor).date()
        except (TypeError, ValueError):
            # Fallback caso venha em formato ISO: '2026-05-19'
            return datetime.fromisoformat(valor).date()
    return None

@sistema_de_relatorio_de_faltas_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def dashboard_faltas():

    hoje = date.today()

    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")
    
    modulacoes = session.get("modulacao") or []
    if isinstance(modulacoes, dict):
        modulacoes = [modulacoes]

    coordenacoes_ids = []

    for mod in modulacoes:
        if modulacao_esta_ativa(mod, hoje):
            coordenacoes_ids.append(mod["unidade"]["coordenacao_regional_id"])

    if nivel_acesso < 2:
        dados_bi = obter_dados_dashboard_faltas_service(coordenacoes_ids=coordenacoes_ids)
    else:
        dados_bi = obter_dados_dashboard_faltas_service()
    
    return render_template("sistema_de_relatorio_de_faltas/dashboard/dashboard_faltas.html", dados=dados_bi, nivel_acesso=nivel_acesso)

@sistema_de_relatorio_de_faltas_blueprint.route("/atualizar_faltas", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def atualizar_faltas():

    if request.method == "GET":
        return redirect(url_for(".dashboard_faltas"))

    arquivo = request.files.get("arquivo_faltas")

    if not arquivo or arquivo.filename == "":
        return jsonify({"status": "erro", "mensagem": "Nenhum arquivo foi selecionado para atualização."}), 400

    nome_seguro = secure_filename(arquivo.filename)
    if not nome_seguro.lower().endswith(".xls"):
        return jsonify({
            "status": "erro",
            "mensagem": "Formato inválido. Envie o relatório no formato .xls exportado pelo SFR.",
        }), 400

    caminho_temporario = None
    try:
        # Salva em arquivo temporário para o pandas/xlrd ler com segurança
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xls") as temp_file:
          arquivo.save(temp_file.name)
          caminho_temporario = temp_file.name

        job_id = registrar_job_atualizacao(session["servidor"]["id"])
        app_real = current_app._get_current_object()

        thread = threading.Thread(
            target=executar_atualizacao_background,
            args=(app_real, job_id, caminho_temporario),
            daemon=True,
        )
        thread.start()

        return jsonify({
            "status": "iniciado",
            "job_id": job_id,
            "status_url": url_for(".status_atualizacao", job_id=job_id),
            "cancelar_url": url_for(".cancelar_atualizacao", job_id=job_id),
        }), 202

    except Exception as e:
        if caminho_temporario and os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)
        return jsonify({
            "status": "erro",
            "mensagem": f"Falha ao iniciar atualização da planilha: {str(e)}",
        }), 500

@sistema_de_relatorio_de_faltas_blueprint.route("/status_atualizacao/<job_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def status_atualizacao(job_id: str):
    job = obter_status_job(job_id)
    if not job:
        return jsonify({"status": "nao_encontrado", "mensagem": "Tarefa de atualização não encontrada."}), 404

    if job["status"] == "concluido" and job.get("resultado"):
        res = job["resultado"]
        flash(
            f"Planilha atualizada com sucesso (Ref: {res['mes_referencia']})! "
            f"Inseridos: {res['registros_inseridos']} | "
            f"Atualizados: {res['registros_atualizados']} | "
            f"Abonados/Removidos: {res['registros_removidos_abono']}.",
            "success",
        )

    return jsonify({
        "status": job["status"],
        "progresso": job["progresso"],
        "mensagem": job["mensagem"],
        "erro": job["erro"],
    })

@sistema_de_relatorio_de_faltas_blueprint.route("/cancelar_atualizacao/<job_id>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def cancelar_atualizacao(job_id: str):
    encontrado = solicitar_cancelamento_job(job_id)
    if not encontrado:
        return jsonify({"status": "nao_encontrado", "mensagem": "Tarefa não encontrada ou já encerrada."}), 404

    return jsonify({
        "status": "cancelamento_solicitado",
        "mensagem": "Interrupção solicitada. Aguardando reversão segura...",
    })

@sistema_de_relatorio_de_faltas_blueprint.route("/exportar_excel", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def exportar_excel_faltas():
    hoje = date.today()
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")

    coordenacoes_restritas_ids = None
    if nivel_acesso < 2:
        modulacoes = session.get("modulacao") or []
        if isinstance(modulacoes, dict):
            modulacoes = [modulacoes]
        coordenacoes_restritas_ids = [
            mod["unidade"]["coordenacao_regional_id"]
            for mod in modulacoes
            if modulacao_esta_ativa(mod, hoje)
        ]

    filtros_ui = request.get_json(silent=True) or {}

    try:
        arquivo_excel, nome_arquivo = gerar_excel_dashboard_faltas_service(
            coordenacoes_restritas_ids=coordenacoes_restritas_ids,
            filtros_ui=filtros_ui,
        )

        return send_file(
            arquivo_excel,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=nome_arquivo,
        )
    except Exception as e:
        return jsonify({
            "status": "erro",
            "mensagem": f"Falha ao gerar arquivo Excel: {str(e)}",
        }), 500