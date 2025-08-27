# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_empenhos.buscar_empenhos import *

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


@sistema_de_empenhos_blueprint.route("/buscar_empenhos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page_buscar_empenhos():
    """
    Rota para buscar os valores de empenho do sistema e calcular as mudanças necessárias.
    """

    # Busca os dados no SIOFI
    data = buscar_empenhos(4)

    # Renderiza a página
    return render_template("sistema_de_empenhos/migrar_empenhos/migrar_empenhos.html", data=data.to_dict('records'))


@sistema_de_empenhos_blueprint.route("/calcular_migracoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page_calcular_migracoes():
    """
    Rota para buscar os valores de empenho do sistema e calcular as mudanças necessárias.
    """

    # Calcula as alterações necessárias
    data, transferencias = calcular_migracoes()

    # Renderiza a página
    return render_template("sistema_de_empenhos/migrar_empenhos/migrar_empenhos.html", data=data.to_dict('records'))