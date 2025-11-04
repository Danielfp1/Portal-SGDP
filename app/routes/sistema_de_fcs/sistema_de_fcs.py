# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for
from sqlalchemy import create_engine

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_acessos.sistema_de_acessos import (get_acessos_paginated)
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_fcs_e_grat_blueprint= Blueprint('sistema_de_fcs_e_grat', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_fcs_e_grat_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    # Renderiza a página
    return render_template("sistema_de_fcs_e_grat/menu/home.html", nivel_acesso=nivel_acesso)

@sistema_de_fcs_e_grat_blueprint.route("/consultar_categoria")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def consultar_categoria_fcs(status_inativa=False):
    
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/consultar_gerais', json={"status_inativa": status_inativa}, headers={"Content-Type": "application/json"})
    data = response.json()
    categorias = data.get("gerais", [])
    
     # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")
    
    return render_template('sistema_de_fcs_e_grat/menu/consultar_categorias_fcs.html', nivel_acesso=nivel_acesso, categorias=categorias)
    
