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

painel_sgdp_blueprint = Blueprint('painel_sgdp', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@painel_sgdp_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Painel SGDP", descricao_nivel_minimo="Usuário")
def menu():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Painel Contratos")

    # Renderiza a página
    return render_template("painel_sgdp/painel_contratos.html", nivel_acesso=nivel_acesso)

@painel_sgdp_blueprint.route("/painel_contratos")
@login_requerido()
@acesso_requerido(sistema="Painel SGDP", descricao_nivel_minimo="Usuário")
def painel_contratos():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Painel Contratos")

    # Renderiza a página
    return render_template("painel_sgdp/painel_contratos/painel_contratos.html", nivel_acesso=nivel_acesso)

@painel_sgdp_blueprint.route("/disciplina_graduacao")
@login_requerido()
@acesso_requerido(sistema="Painel SGDP", descricao_nivel_minimo="Usuário")
def disciplina_graduacao():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("")

    # Renderiza a página
    return render_template("painel_sgdp/disciplina_graduacao/disciplina_graduacao.html", nivel_acesso=nivel_acesso)

@painel_sgdp_blueprint.route("/organograma")
@login_requerido()
@acesso_requerido(sistema="Painel SGDP", descricao_nivel_minimo="Usuário")
def organograma():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("")

    # Renderiza a página
    return render_template("painel_sgdp/organograma/organograma.html", nivel_acesso=nivel_acesso)

