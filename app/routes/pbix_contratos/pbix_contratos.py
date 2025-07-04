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

pbix_contratos_blueprint = Blueprint('painel_contratos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@pbix_contratos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Painel Contratos", descricao_nivel_minimo="Usuário")
def home():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Painel Contratos")

    # Renderiza a página
    return render_template("pbix_contratos/painel_contratos.html", nivel_acesso=nivel_acesso)
