# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from flask import Blueprint, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atestados_blueprint = Blueprint("sistema_de_atestados", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

import app.routes.sistema_de_atestados.encaminhamentos_route
import app.routes.sistema_de_atestados.atestados_route
import app.routes.sistema_de_atestados.devolucoes_route
import app.routes.sistema_de_atestados.controle_permissoes_route

################################################################################################################################################################################################
# Rota home page
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def home_page():
    """
    Rota para a página inicial do sistema de atestados.

    - /home (GET) - Rota para a página inicial do sistema de atestados.

    Return:
        render_template: Template HTML da página inicial do sistema de atestados.
    """

    # Busca o nível de acesso do usuário nesse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Atestados")

    # Renderiza a página
    return render_template(
        "sistema_de_atestados/home/home.html",
        nivel_acesso=nivel_acesso,
        hide_btn_voltar=True,
    )