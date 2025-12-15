# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, flash, redirect, request, render_template, url_for

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_referencias_blueprint = Blueprint('sistema_de_referencias', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_referencias_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Referências", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Referencias.

    - / (GET) - Rota para a página inicial do Sistema de Referencias.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Referencias.
    """

    # Busca os parâmetros da URL
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    # Busca os dados da página
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_referencias/consultar_referencias', json={"query": query, "page": page})
    json = response.json()
    referencias = json["data"]
    pages = json["pages"]

    # Renderiza a página
    return render_template("sistema_de_referencias/home/home.html", 
        referencias=referencias,
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=pages)


@sistema_de_referencias_blueprint.route("/alterar_referencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Referências", descricao_nivel_minimo="Usuário")
def home_page_alterar_referencia():
    """
    Rota para conceder acesso a um usuário em um sistema.

    - / (POST) - Rota para conceder acesso a um usuário em um sistema.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Referencias.
    """

    # Busca os dados da requisição
    referencia_id = request.form.get("referencia_id")
    fechamento_real = request.form.get("Fechamento_Real_da_Folha_de_Pagamento")
    fechamento_frequencia = request.form.get("Fechamento_Real_da_Frequencia")

    # Envia os dados para a API
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_referencias/alterar_referencia", json={
        "referencia_id": referencia_id,
        "fechamento_real": fechamento_real,
        "fechamento_frequencia": fechamento_frequencia
    })
    json = response.json()
    flash(json["message"], category=json["status"])

    # Redireciona para a página inicial
    return redirect(url_for("sistema_de_referencias.home_page"))