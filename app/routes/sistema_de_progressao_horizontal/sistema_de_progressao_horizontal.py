# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import os
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.services.sistema_de_progressao_horizontal.criar_planilha_inicial import criar_planilha_inicial
from app.services.sistema_de_progressao_horizontal.criar_portaria import criar_portaria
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
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def home():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    # Renderiza a página
    return render_template("sistema_de_progressao_horizontal/home.html", nivel_acesso=nivel_acesso)

@sistema_de_progressao_horizontal_blueprint.route("/planilha_inicial")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def baixar_planilha_inicial():
    try:
        criar_planilha_inicial()
        flash("Planilha criada com sucesso!", "success")
    except:
        flash("Erro ao criar planilha.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/criar_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def criar_portaria_sei_word():
    try:
        criar_portaria('202500006017260')
        flash("Portaria criada com sucesso!", "success")
    except:
        flash("Erro ao criar portaria.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))