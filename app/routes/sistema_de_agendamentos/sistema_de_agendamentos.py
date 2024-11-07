# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint
from flask import render_template
from flask_login import login_required, current_user

# Imports locais
from app.config.acessos import acesso_requerido
from app.services.sistema_de_agendamentos.sistema_de_agendamentos import get_agendamentos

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

    # Busca a coordenação regional do usuário
    coordenacao_regional = current_user.servidor.vinculos[0].modulacoes_ativas[0].unidade.coordenacao_regional

    # Busca os agendamentos da coordenação regional
    agendamentos = get_agendamentos(coordenacao_regional.id)

    # Renderiza a página
    return render_template("sistema_de_agendamentos/home.html", agendamentos=agendamentos, coordenacao_regional=coordenacao_regional.nome)

