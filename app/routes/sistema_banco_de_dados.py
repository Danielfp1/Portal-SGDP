from flask import Blueprint, render_template
from flask_login import login_required

from app.services.sistema_banco_de_dados import get_tables_data

from app.config.acessos import acesso_requerido

sistema_de_banco_de_dados = Blueprint('sistema_de_banco_de_dados', __name__)

@sistema_de_banco_de_dados.route("/")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Administrador")
def home():
    """
    Rota para a página home do sistema de banco de dados.

    - / (GET) - Renderiza a página home.html

    Returns:
        render_template: Renderiza a página home.html
    """

    # Obtém alguns dados de cada tabela do banco de dados
    table_data = get_tables_data()

    # Renderiza a página home.html
    return render_template("sistema_banco_de_dados/home.html", table_data=table_data)