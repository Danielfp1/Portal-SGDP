# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_horizontal_blueprint = Blueprint('sistema_de_progressao_horizontal', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_progressao_horizontal_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="PBIX Resumo da Folha", descricao_nivel_minimo="Usuário")
def home():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("PBIX Resumo da Folha")

    # Renderiza a página
    return render_template("sistema_de_progressao_horizontal/home.html", nivel_acesso=nivel_acesso)

@sistema_de_progressao_horizontal_blueprint.route("/resumo_da_folha")
@login_requerido()
@acesso_requerido(sistema="PBIX Resumo da Folha", descricao_nivel_minimo="Usuário")
def menu_planilha_inicial():
    pass