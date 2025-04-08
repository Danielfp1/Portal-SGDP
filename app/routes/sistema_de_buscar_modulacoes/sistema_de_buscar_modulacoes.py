# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_declaracoes_da_suponto.sistema_de_declaracoes_da_suponto import inserir_declaracao_service, buscar_periodos_service

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_buscar_modulacoes_blueprint = Blueprint('sistema_de_buscar_modulacoes', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_buscar_modulacoes_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Declarações da SUPONTO.

    - / (GET) - Rota para a página inicial do Sistema de Declarações da SUPONTO.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Declarações da SUPONTO.
    """
    
    # Renderiza a página
    return render_template("sistema_de_buscar_modulacoes/home/home.html")


@sistema_de_buscar_modulacoes_blueprint.route("/buscar_vinculos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações", descricao_nivel_minimo="Usuário")
def buscar_vinculos():
    """
    Rota para buscar vínculos.
    """

    pass