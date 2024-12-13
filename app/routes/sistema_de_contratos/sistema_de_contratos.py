# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.utils.acessos_utils import acesso_requerido
from app.services.sistema_de_contratos.sistema_de_contratos import get_contratos_prestes_a_vencer

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_contratos_blueprint = Blueprint('sistema_de_contratos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_contratos_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema de Contratos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de contratos.

    - / (GET) - Rota para a página inicial do sistema de contratos.

    Returns:
        render_template: Template HTML da página inicial do sistema de contratos.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = [acesso.nivel_acesso for acesso in current_user.acessos if acesso.sistema.nome == "Sistema de Contratos"][0].id

    # Renderiza a página
    return render_template("sistema_de_contratos/home/home.html", nivel_acesso=nivel_acesso)


@sistema_de_contratos_blueprint.route("/relatorio_de_vencimentos")
@login_required
@acesso_requerido(sistema="Sistema de Contratos", descricao_nivel_minimo="Usuário")
def relatorio_de_vencimentos_page():
    """
    Rota para a página de relatório de vencimentos do sistema de contratos.

    - /relatorio_de_vencimentos (GET) - Rota para a página de relatório de vencimentos do sistema de contratos.

    Returns:
        render_template: Template HTML da página de relatório de vencimentos do sistema de contratos.
    """

    # Busca os argumentos da URL
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Busca os contratos prestes a vencer
    contratos_paginated = get_contratos_prestes_a_vencer()

    # Renderiza a página
    return render_template("sistema_de_contratos/relatorio_de_vencimentos/relatorio_de_vencimentos.html", contratos=contratos_paginated["contratos"], query=query, page=contratos_paginated["page"], pages=contratos_paginated["pages"], total=contratos_paginated["total"])