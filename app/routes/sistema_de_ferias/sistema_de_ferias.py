# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date
import datetime
import calendar
# Imports de terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_ferias.sistema_de_ferias import (
    buscar_processos_sei_service, 
    buscar_dados_ferias_por_processo_service, 
    buscar_processos_sei_service, 
    cadastrar_ferias_service, 
    buscar_ferias_cadastradas_service, 
    verificar_vinculos_por_cpf_service,
    atualizar_processos_sei_service
)
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei_sufop import atualizar_processos_sei_sufop

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ferias_blueprint = Blueprint('sistema_de_ferias', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ferias_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de férias.

    - /home (GET) - Rota para a página inicial do sistema de férias.

    Returns:
        render_template: Template HTML da página inicial do sistema de férias.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias")

    # Registra o log de acesso ao sistema
    # registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou o sistema de férias")

    # Renderiza a página
    return render_template("sistema_de_ferias/home/home.html", nivel_acesso=nivel_acesso)

@sistema_de_ferias_blueprint.route("/processos_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def processos_sei_page():
    """
        Rota para a página de processos SEI.
    
        - / (GET) - Rota para a página de validação de férias coletivas.
    
        Returns:
            render_template: Template HTML da página de cadastro de férias.
    """
    
    try:
        data =  buscar_processos_sei_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))
        
        return render_template(
            "sistema_de_ferias/processos_sei/processos_sei.html",
            processos=data["processos"],
            quantidade=data["quantidade"],
        )

    except Exception as e:

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/processos_sei/atualizar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def atualizar_processos_sei():
    """
    Endpoint acionado pelo botão "Atualizar" da página de Processos SEI.

    - /processos_sei/atualizar (POST)

    Extrai do SEI os processos abertos da unidade SEDUC/SUFOP-06630 e
    sincroniza a tabela SGDP_PROCESSOS_SEI apenas para essa unidade.
    """

    try:

        resultado = atualizar_processos_sei_service()

        return resultado

    except Exception as e:
        logging.error("Erro ao atualizar os processos SEI da SUFOP: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao atualizar os processos SEI."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/verificar_vinculos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def verificar_vinculos_por_cpf():
    """
    Endpoint acionado pelo modal "Criar processo" da página de Processos SEI.

    - /processos_sei/verificar_vinculos?cpf=... (GET)

    Recebe o CPF de um servidor e retorna os vínculos dele com a indicação
    de quais já possuem um processo de férias associado e quais ainda não.
    """

    try:

        cpf = request.args.get("cpf")

        if not cpf:
            return jsonify({"status": "error", "message": "Informe um CPF."}), 400

        resultado = verificar_vinculos_por_cpf_service(cpf)

        if resultado["status"] != "success":
            return jsonify(resultado), 404

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao verificar vínculos por CPF: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/consultar_ferias_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def consultar_ferias_sei_page():
    """
        Rota para a página de consulta das férias já cadastradas nos processos SEI.

        - /consultar_ferias_sei (GET)

        Returns:
            render_template: Template HTML da página de consulta de férias SEI.
    """

    try:
        
        data = buscar_ferias_cadastradas_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))

        return render_template(
            "sistema_de_ferias/consultar_ferias_sei/consultar_ferias_sei.html",
            ferias=data["ferias_cadastradas"],
        )

    except Exception as e:

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar as férias cadastradas: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/buscar_dados_ferias_por_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def buscar_dados_ferias_por_processo():
    """
    Endpoint para buscar dados do servidor atraves do processo informado.
    """
    try:
        
        processo = request.args.get("processo")
        
        # Executa o service
        resultado = buscar_dados_ferias_por_processo_service(processo)
        
        # Retorna a resposta em formato JSON para o JavaScript
        if resultado["status"] != "success":
            return jsonify(resultado), 404
        
        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao buscar os dados do servidor: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500
    
@sistema_de_ferias_blueprint.route("/cadastrar_ferias",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias",descricao_nivel_minimo="Usuário")
def cadastrar_ferias():
    """
    Endpoint responsável por cadastrar as férias.

    - /cadastrar_ferias (POST)

    Recebe os dados do formulário e encaminha
    para o service responsável pela comunicação
    com a API.
    """

    try:

        dados = request.get_json(silent=True)

        if not dados:
            return jsonify({"status": "error","message": "Nenhum dado foi enviado."}), 400

        resultado = cadastrar_ferias_service(dados, session['usuario']['id'])

        if resultado["status"] != "success":
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao cadastrar férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500