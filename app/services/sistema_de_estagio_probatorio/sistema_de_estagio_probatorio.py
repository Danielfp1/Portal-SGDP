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
from app.services.sistema_de_ferias_coletivas.sistema_de_ferias_coletivas import buscar_ferias_coletivas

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


@sistema_de_ferias_coletivas_blueprint.route("/validar_ferias")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def validar_ferias_page():
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """

    # Busca os dados da página  
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 15, type=int)

    # Busca as férias coletivas de acordo com a unidade do servidor
    ferias_coletivas = buscar_ferias_coletivas(page, per_page)

    # Registra o log de acesso ao sistema
    registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou a página de validação de férias coletivas")

    # Renderiza a página
    return render_template("sistema_de_ferias_coletivas/validar_ferias/validar_ferias.html", ferias_coletivas=ferias_coletivas, voltar_href=url_for('sistema_de_ferias_coletivas.home_page'))
