# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_ferias_coletivas(page: int, per_page: int):
    """
    Busca as férias coletivas de acordo com o usuário do sistema
    """

    try:

        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas", json={"unidade_id": session['modulacao']['unidade'], "page": page, "per_page": per_page})
        return response.json()
    
    except Exception as e:

        logging.error(f"Erro ao buscar férias coletivas: {e}")
        return []



