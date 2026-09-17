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
def portal_calculo_tempo(processo, vinculo_id):
    servidor = {}
    hist_raw = {"remunerados": [], "sem_remuneracao": [], "averbacoes": []}
    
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
                
                # Garante que evolucao_funcional exista no dict do servidor para o Jinja
                if "evolucao_funcional" not in servidor:
                    servidor["evolucao_funcional"] = []

                historico = data.get("historico") or {}
                if isinstance(historico, dict):
                    hist_raw = historico.get("dados", historico)
                else:
                    hist_raw = historico or hist_raw
                    
                if not isinstance(hist_raw, dict):
                    hist_raw = {
                        "remunerados": [],
                        "sem_remuneracao": [],
                        "averbacoes": [],
                        "licencas_premio": []
                    }
                
                # Assegura chaves de licenças prêmio se vierem no histórico ou raiz
                if "licencas_premio" not in hist_raw:
                    hist_raw["licencas_premio"] = data.get("licencas_premio", [])
            else:
                print(f"Erro na rota portal: resposta {response.status_code}")
        except Exception as e:
            print(f"Erro na rota portal: {e}")
            traceback.print_exc() # Imprime o erro completo no console para debug

    return render_template(
        "sistema_de_cadastro_de_processos/calculo_tempo/calculo_tempo.html",
        hide_btn_voltar=True,
        servidor=servidor,
        hist_raw=hist_raw,
        historico=hist_raw, # Passado para evitar erro na seção V
        processo=processo,
        vinculo_id=vinculo_id,
    )

@calculo_tempo_blueprint.route("/salvar_historico", methods=["POST"])
@login_requerido()
def salvar_historico_portal():
    try:
        dados = request.get_json()

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/salvar_historico",
            json=dados
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@calculo_tempo_blueprint.route("/get_evolucao_funcional", methods=["POST"])
@login_requerido()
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
        return jsonify({"error": str(e)}), 500