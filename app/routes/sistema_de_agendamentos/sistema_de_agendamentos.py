# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint
from flask import render_template
from flask_login import login_required

# Imports locais
from app.config.acessos import acesso_requerido


################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_agendamentos_blueprint = Blueprint('sistema_de_agendamentos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_agendamentos_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema de Agendamentos", nivel_minimo="Desenvolvedor")
def home():
    """
    Rota para a página principal do sistema de agendamentos.

    - / (GET) - Rota para a página principal do sistema de agendamentos.

    Returns:
        render_template: Template HTML da página principal do sistema de agendamentos.
    """

    # Renderiza a página
    return render_template("sistema_de_agendamentos/home.html")

