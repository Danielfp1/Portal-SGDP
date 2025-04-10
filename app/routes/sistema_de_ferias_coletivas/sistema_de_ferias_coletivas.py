# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ferias_coletivas_blueprint = Blueprint('sistema_de_ferias_coletivas', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ferias_coletivas_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de férias coletivas.

    - /home (GET) - Rota para a página inicial do sistema de férias coletivas.

    Returns:
        render_template: Template HTML da página inicial do sistema de férias coletivas.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias Coletivas")

    # Registra o log de acesso ao sistema
    registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou o sistema de férias coletivas")

    # Renderiza a página
    return render_template("sistema_de_ferias_coletivas/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)

