# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.config.db import db

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_contratos_inclusao_blueprint = Blueprint('sistema_de_contratos_inclusao', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_contratos_inclusao_blueprint.route('/')
@login_requerido()
@acesso_requerido('Sistema de Inclusão', 'Usuário')
def home_page():
    """
    Renderiza a página inicial do sistema de inclusão
    """

    # Busca o nível de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Inclusão")

    return render_template("sistema_de_contratos/sistema_de_inclusao/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)
