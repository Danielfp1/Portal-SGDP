# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_inclusao_blueprint = Blueprint('sistema_de_inclusao', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_inclusao_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema do Processo Seletivo Simplificado")

    # Renderiza a página
    return render_template("sistema_de_inclusao/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)