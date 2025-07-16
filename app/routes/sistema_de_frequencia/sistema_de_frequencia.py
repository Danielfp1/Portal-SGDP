# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_frequencia_blueprint = Blueprint('sistema_de_frequencia', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_frequencia_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de frequência.
    """

    # Renderiza a página
    return render_template("sistema_de_frequencia/home/home.html", hide_btn_voltar=True)


@sistema_de_frequencia_blueprint.route("/lancar_devolucoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def lancar_devolucoes_page():
    """
    Rota para a página de devoluções.
    """

    # Renderiza a página
    return render_template("sistema_de_frequencia/lancar_devolucoes/lancar_devolucoes.html")