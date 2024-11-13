# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.config.acessos import acesso_requerido
from app.services.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import get_processos

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_do_processo_seletivo_simplificado_blueprint = Blueprint('sistema_do_processo_seletivo_simplificado', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_do_processo_seletivo_simplificado_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Desenvolvedor")
def home():
    """
    Rota para a página principal do processo seletivo.

    - / (GET) - Rota para a página principal do processo seletivo.

    Returns:
        render_template: Template HTML da página principal do processo seletivo.
    """

    # Busca os processos seletivos simplificados cadastrados no banco de dados
    processos = get_processos()

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/sistema_do_processo_seletivo_simplificado.html", processos=processos)