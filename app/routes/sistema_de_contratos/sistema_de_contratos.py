# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.config.acessos import acesso_requerido
from app.services.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import get_processos

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_contratos_blueprint = Blueprint('sistema_de_contratos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_contratos_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema de Contratos", nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de contratos.

    - / (GET) - Rota para a página inicial do sistema de contratos.

    Returns:
        render_template: Template HTML da página inicial do sistema de contratos.
    """

    # Renderiza a página
    return render_template("sistema_de_contratos/home/home.html")