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
from app.services.sistema_de_ferias.sistema_de_ferias import buscar_processos_sei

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
        data =  buscar_processos_sei()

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
    
    return redirect(url_for("sistema_de_ferias.home_page", **request.args))
    