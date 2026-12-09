# Imports padrões
import logging
import os
import traceback
import requests
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from selenium.common.exceptions import TimeoutException, WebDriverException
from datetime import datetime
import json
import re

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_cadastro_de_processos.processos_sei_service import listar_processos_por_unidade_e_atribuicao
from app.services.sistema_de_cadastro_de_processos.criar_documento import inserir_documento_service
from app.services.sistema_de_cadastro_de_processos.consulta_sei import consultar_sei
from app.services.sistema_de_cadastro_de_processos.atualizar_processos_unidade import executar_atualizacao_sei_por_unidade_service
from app.services.sistema_de_cadastro_de_processos.historico_funcional import *
from app.services.sistema_de_cadastro_de_processos.gemos_mdl.gemos_mdl import ocorrencia_modulacoes, ocorrencia_modulacoes_lote
from app.services.sistema_de_cadastro_de_processos.suspe_sfr.suspe_sfr import inativar_servidor_bot, inativar_servidores_lote_bot
from app.services.sistema_de_cadastro_de_processos.suap.geral import *
from app.utils.acessos_utils import save_user_data
from app.services.sistema_de_cadastro_de_processos.suap.lote import executar_lote
from app.services.sistema_de_cadastro_de_processos.gefop.etapa_final import finalizar_vinculo_rhnet
from app.services.sistema_de_cadastro_de_processos.gefop.lote_finalizar import executar_lote_finalizar
from app.services.sistema_de_cadastro_de_processos.suap.retificados.geral_retificado import gerar_docs_retificados
from app.services.sistema_de_cadastro_de_processos.suap.retificados.lote_retificado import executar_lote_retificados
from app.services.sistema_de_documentos_sei.sgdp.processos_sei_sgdp import listar_processos_por_unidade_e_atribuicao_sgdp

calculo_tempo_blueprint = Blueprint(
	"sistema_de_cadastro_de_processos_calculo_tempo",
	__name__,
)

@calculo_tempo_blueprint.route("/calculo_tempo/<processo>/<int:vinculo_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_calculo_tempo(processo, vinculo_id):
    servidor = {}
    hist_raw = {"remunerados": [], "sem_remuneracao": [], "averbacoes": []}
    historico_salvo = None
    
    if vinculo_id > 0:
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
                json={"vinculo_id": vinculo_id, "processo": processo},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json() or {}
                servidor = data.get("servidor") or {}
                
                if "evolucao_funcional" not in servidor:
                    servidor["evolucao_funcional"] = []

                historico = data.get("historico") or {}
                if isinstance(historico, dict):
                    hist_raw = historico
                
                # Se for primeira análise, retorna None/Null. Se já foi analisado, traz o JSON salvo.
                historico_salvo = data.get("historico_json_salvo")
            else:
                print(f"Erro na rota portal: resposta {response.status_code}")
        except Exception as e:
            logging.error(f"Erro em portal_calculo_tempo: {e}\n{traceback.format_exc()}")

    return render_template(
        "sistema_de_cadastro_de_processos/calculo_tempo/calculo_tempo.html",
        hide_btn_voltar=True,
        servidor=servidor,
        hist_raw=hist_raw,
        historico=hist_raw,
        historico_json=json.dumps(historico_salvo) if historico_salvo else 'null',
        processo=processo,
        vinculo_id=vinculo_id,
    )

@calculo_tempo_blueprint.route("/salvar_historico", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def salvar_historico_portal():
    try:
        dados = request.get_json()
        usuario_id = session["usuario"]["id"]
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/salvar_historico",
            json={**dados, "usuario_id": usuario_id}
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em salvar_historico_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@calculo_tempo_blueprint.route("/get_evolucao_funcional", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_get_evolucao_funcional():
    try:
        data = request.get_json() or {}
        vinculo_id = data.get('vinculo_id')

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_evolucao_funcional",
            json={"vinculo_id": vinculo_id}
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em portal_get_evolucao_funcional: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@calculo_tempo_blueprint.route("/get_dados_calculo_tempo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_dados_calculo_tempo_portal():
    try:
        dados = request.get_json()
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
            json=dados
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em get_dados_calculo_tempo_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@calculo_tempo_blueprint.route("/historico_funcional/<processo>/<int:vinculo_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def historico_funcional(processo, vinculo_id):
    servidor = {}
    historico_salvo = {}
    
    if vinculo_id > 0:
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
                json={"vinculo_id": vinculo_id, "processo": processo},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json() or {}
                servidor = data.get("servidor") or {}
                if "evolucao_funcional" not in servidor:
                    servidor["evolucao_funcional"] = []
                    
                historico = data.get("historico") or {}
                if isinstance(historico, dict):
                    historico_salvo = historico.get("dados", historico) or {}
                else:
                    historico_salvo = historico or {}
        except Exception as e:
            logging.error(f"Erro em historico_funcional: {e}\n{traceback.format_exc()}")

    return render_template(
        "sistema_de_cadastro_de_processos/historico_funcional/historico_funcional.html",
        processo=processo,
        vinculo_id=vinculo_id,
        servidor=servidor,
        historico_json=json.dumps(historico_salvo)
    )