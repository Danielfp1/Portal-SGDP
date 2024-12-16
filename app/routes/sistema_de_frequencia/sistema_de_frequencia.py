# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.utils.acessos_utils import acesso_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_frequencia_blueprint = Blueprint('sistema_de_frequencia', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_frequencia_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de frequência.

    - / (GET) - Rota para a página inicial do sistema de frequência.

    Returns:
        render_template: Template HTML da página inicial do sistema de frequência.
    """

    # Renderiza a página
    return render_template("sistema_de_frequencia/home/home.html", hide_btn_voltar=True, title="SISTEMA DE FREQUÊNCIA")


@sistema_de_frequencia_blueprint.route("/lancamentos_em_massa")
@login_required
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def lancamentos_em_massa_page():
    """
    Rota para a página de lançamentos em massa.

    - / (GET) - Rota para a página de lançamentos em massa.

    Returns:
        render_template: Template HTML da página de lançamentos em massa.
    """

    # Renderiza a página
    return render_template("sistema_de_frequencia/lancamentos_em_massa/lancamentos_em_massa.html")