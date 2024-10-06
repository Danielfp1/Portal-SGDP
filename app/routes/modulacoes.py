from flask import Blueprint, render_template
from flask_login import login_required

from app.services.modulacoes import get_modulacoes

modulacoes_page = Blueprint('modulacoes_page', __name__)

@modulacoes_page.route("/modulacoes")
@login_required
def modulacoes():
    """
    Rota para modulações de servidores autenticados.

    - /modulacoes (GET) - Renderiza a página de modulações.

    Returns:
        render_template: Template HTML de modulações.
    """

    # Buscar modulações do servidor autenticado
    modulacoes = get_modulacoes()
    
    # Renderizar página de modulações
    return render_template("modulacoes/modulacoes.html", modulacoes=modulacoes)
