# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import date,datetime
# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from ...forms.sistema_de_progressao_promove.calcular_progressao_page import Calcular_progressao_form
from ...forms.sistema_de_progressao_promove.controle_progressao_page import (
    Buscar_servidor,
    Docs_aperfeicoamento_servidor,
    Docs_titulacao_geral,
    Docs_assuncoes_unicas,
    Docs_assuncoes_mensais_agente_gestor,
    Docs_assuncoes_mensais_fcs_grats_conselho_prioritaria,
    Docs_dados_servidor_chefia
)
from ...services.sistema_de_progressao_promove.calcular_progressao.calcular_progressao_page import (
    calcular_progressao_service,
    detalhar_servidor_service,
    gerar_requisicao_progressao_service
)
from ...services.sistema_de_progressao_promove.controle_progressao.controle_progressao_service import (
    buscar_lista_solicitados_service
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_promove_blueprint= Blueprint('sistema_de_progressao_promove', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def home_page():
    """
    #
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Promove")

    # Renderiza a página
    return render_template("sistema_de_progressao_promove/home.html",
                            nivel_acesso=nivel_acesso,
                            hide_btn_voltar=True,
                           )


################################################################################################################
################################## CÁLCULO DE PROGRESSÕES PROMOVE ##############################################
################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/calcular_progressao_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def calcular_progressao_page():
    """
    #
    """
    form_calcular_progressao = Calcular_progressao_form()

    # Renderiza a página
    return render_template("sistema_de_progressao_promove/calcular_progressao_page/calcular_progressao_page.html",
                           hide_btn_voltar=True,
                           form_calcular_progressao=form_calcular_progressao,
                        )


@sistema_de_progressao_promove_blueprint.route("/calcular_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def calcular_progressao():
    _request = request.get_json()
    dados_form = _request["dados_form"]

    if not dados_form:
        return {"status": "error", "message": "Dados do formulário não enviados.", "data": "error"}, 400

    response = calcular_progressao_service(dados_form)
    if response["status"] == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/buscar_detalhes_servidor", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def buscar_detalhes_servidor():
    servidor_cpf = request.args.get("servidor_cpf")
    dt_inicio_pontos = request.args.get("dt_inicio_pontos")

    if not servidor_cpf:
        return {"status": "error", "message": "Dados do formulário não enviados.", "data": "error"}, 400

    response = detalhar_servidor_service(servidor_cpf, dt_inicio_pontos)
    if response["status"] == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/gerar_requisicao_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def gerar_requisicao_progressao():
    json = request.get_json()
    dados_form = json.get("dados_form")

    response = gerar_requisicao_progressao_service(dados_form)
    if response["status"] == "success":
        return response, 200
    return response, 500


################################################################################################################
################################## CONTROLE DE PROGRESSÕES PROMOVE #############################################
################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/controle_progressao_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def controle_progressao_page():
    buscar_servidor_form = Buscar_servidor()

    # Docs
    dados_servidor_chefia_form = Docs_dados_servidor_chefia()
    aperfeicoamento_servidor_form = Docs_aperfeicoamento_servidor()
    titulacao_geral_form = Docs_titulacao_geral()
    assuncoes_unicas_form = Docs_assuncoes_unicas()
    assuncoes_mensais_agente_gestor_form = Docs_assuncoes_mensais_agente_gestor()
    assuncoes_mensais_fcs_grats_conselho_prioritaria_form = Docs_assuncoes_mensais_fcs_grats_conselho_prioritaria()

    try:
        servidores_solicitados = list()
        # servidores_solicitados = buscar_lista_solicitados_service()


        if request.method == "POST":
            # if buscar_servidor_form
            ...

    except Exception as e:
        logging.error(f"Erro: {e}")
    else:
        return render_template("sistema_de_progressao_promove/controle_progressao_page/controle_progressao_page.html",
                            hide_btn_voltar=True,
                            buscar_servidor_form=buscar_servidor_form,
                            aperfeicoamento_servidor_form=aperfeicoamento_servidor_form,
                            titulacao_geral_form=titulacao_geral_form,
                            assuncoes_unicas_form=assuncoes_unicas_form,
                            assuncoes_mensais_agente_gestor_form=assuncoes_mensais_agente_gestor_form,
                            assuncoes_mensais_fcs_grats_conselho_prioritaria_form=assuncoes_mensais_fcs_grats_conselho_prioritaria_form,
                            dados_servidor_chefia_form=dados_servidor_chefia_form,
                            servidores_solicitados=servidores_solicitados
                            )