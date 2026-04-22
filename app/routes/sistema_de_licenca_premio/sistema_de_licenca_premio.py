# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import json
from io import BytesIO

from flask import Blueprint, Response, jsonify, request, render_template, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.routes.sistema_de_licenca_premio.mocks.preview_pdf_ficha_de_analise import mock

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_licenca_premio_blueprint = Blueprint("sistema_de_licenca_premio", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_licenca_premio_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de licenca_premio.

    - / (GET) - Rota para a página inicial do sistema de licenca_premio.

    Returns:
        render_template: Template HTML da página inicial do sistema de licenca_premio.
    """
    return render_template("sistema_de_licenca_premio/home/home.html")


################################################################################################################################################################################################
# Helpers
################################################################################################################################################################################################

