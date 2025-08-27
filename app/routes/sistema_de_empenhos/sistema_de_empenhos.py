# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_empenhos_blueprint = Blueprint('sistema_de_empenhos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_empenhos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de empenhos.

    - /home (GET) - Rota para a página inicial do sistema de empenhos.

    Returns:
        render_template: Template HTML da página inicial do sistema de empenhos.
    """

    # Renderiza a página
    return render_template("sistema_de_empenhos/home/home.html", hide_btn_voltar=True)