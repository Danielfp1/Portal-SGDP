# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from io import BytesIO

from flask import Blueprint, Response, render_template, request, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import gerar_preview_pdf_local_bytes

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


@sistema_de_licenca_premio_blueprint.route("/ficha_de_analise", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def ficha_de_analise_page():
    """Página dedicada à pré-visualização da ficha de análise (PDF mock)."""
    return render_template("sistema_de_licenca_premio/home/pagina_ficha_de_analise.html")


@sistema_de_licenca_premio_blueprint.route("/preview_pdf_local/arquivo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Usuário")
def preview_pdf_local_arquivo():
    """Devolve o PDF de teste (mock) para uso com ``fetch`` na página de pré-visualização."""
    tamanho = (request.args.get("t") or "m").strip().lower()
    pdf_bytes = gerar_preview_pdf_local_bytes(tamanho)
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="preview_ficha_de_analise.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="preview_ficha_de_analise.pdf"'
    return response