# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_gratificacao_de_formacao_avancada_blueprint = Blueprint('sistema_de_gratificacao_de_formacao_avancada', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/")
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """
    return render_template("sistema_de_gratificacao_de_formacao_avancada/menu/menu.html")