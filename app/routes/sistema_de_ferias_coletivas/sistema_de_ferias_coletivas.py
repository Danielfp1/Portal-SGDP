# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_ferias_coletivas.sistema_de_ferias_coletivas import (
    buscar_ferias_coletivas,
    buscar_ocorrencias_modal
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ferias_coletivas_blueprint = Blueprint('sistema_de_ferias_coletivas', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ferias_coletivas_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de férias coletivas.

    - /home (GET) - Rota para a página inicial do sistema de férias coletivas.

    Returns:
        render_template: Template HTML da página inicial do sistema de férias coletivas.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias Coletivas")

    # Registra o log de acesso ao sistema
    registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou o sistema de férias coletivas")

    # Renderiza a página
    return render_template("sistema_de_ferias_coletivas/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)


@sistema_de_ferias_coletivas_blueprint.route("/consultar_ferias")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def consultar_ferias_page():
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """

    # Buscar função de requisição da API em serviços
    try:
        return buscar_ferias_coletivas()
    except Exception as e:
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

@sistema_de_ferias_coletivas_blueprint.route('/consultar_ferias/validar_ferias/<string:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def validar_ferias_page(vinculo_id):
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """

@sistema_de_ferias_coletivas_blueprint.route("/buscar_ocorrencias/<string:vinculo_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def buscar_ocorrencias_route(vinculo_id):
    """
    Busca os dados da cessão de acordo com o ID
    """
    try:
        return buscar_ocorrencias_modal(vinculo_id)
    except Exception as e:
        logging.error('Erro ao buscar dados ocorrências das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro interno ao buscar ocorrências."}), 500