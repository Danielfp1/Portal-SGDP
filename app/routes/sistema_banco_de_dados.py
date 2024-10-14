from flask import Blueprint, request
from flask import jsonify
from flask import redirect
from flask import render_template
from flask import url_for
from flask_login import login_required

from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_tables_data
from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_webscraping_info
from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_update_info

from app.services.sistema_banco_de_dados.webscraping.buscar_analitico import buscar_analitico     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import buscar_cargos         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_escola_estrutura import buscar_escola_estrutura # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_folha import buscar_folha           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import buscar_funcoes # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_rubricas import buscar_rubricas     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_unidades import buscar_unidades     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()

from app.config.acessos import acesso_requerido

sistema_banco_de_dados = Blueprint('sistema_banco_de_dados', __name__)

@sistema_banco_de_dados.route("/")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def home():
    """
    Rota para a página principal do sistema de banco de dados.

    - / (GET) - Redireciona para a rota /webscraping

    Returns:
        redirect: Redireciona para a rota /webscraping
    """

    return redirect(url_for('sistema_banco_de_dados.webscraping'))


@sistema_banco_de_dados.route("/visualizacao")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def visualizacao():
    """
    Rota para a página de visualização do sistema de banco de dados.

    - / (GET) - Renderiza a página visualizacao.html

    Returns:
        render_template: Renderiza a página de visualização.html
    """

    # Obtém alguns dados de cada tabela do banco de dados
    table_data = get_tables_data()

    # Renderiza a página
    return render_template("sistema_banco_de_dados/visualizacao/visualizacao.html", table_data=table_data)


@sistema_banco_de_dados.route("/webscraping")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def webscraping():
    """
    Rota para a página de webscraping do sistema de banco de dados.

    - /webscraping (GET) - Renderiza a página webscraping.html

    Returns:
        render_template: Renderiza a página webscraping.html
    """

    # Obtém alguns dados de cada tabela do banco de dados
    webscrapings = get_webscraping_info()

    # Renderiza a página
    return render_template("sistema_banco_de_dados/webscraping/webscraping.html", webscrapings=webscrapings)


@sistema_banco_de_dados.route("/atualizacao")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def atualizacao():
    """
    Rota para a página de atualização do sistema de banco de dados.

    - /atualizacao (GET) - Renderiza a página atualizacao.html

    Returns:
        render_template: Renderiza a página atualizacao.html
    """

    # Obtém alguns dados de cada tabela do banco de dados
    atualizacoes = get_update_info()

    # Renderiza a página
    return render_template("sistema_banco_de_dados/atualizacao/atualizacao.html", atualizacoes=atualizacoes)


@sistema_banco_de_dados.route("/webscraping", methods=["POST"])
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def webscrap_resource():
    """
    Rota para executar as funções de webscraping.

    - /webscraping (POST) - Executa a função de webscraping solicitada.

    Returns:
        jsonify: Retorna a resposta da função de webscraping.
    """

    # Obtém o corpo da requisição
    body = request.json

    # Obtém a função a ser executada
    funcao = body.get("funcao")

    # Executa a função
    resposta = eval(funcao)

    # Retorna a resposta
    return jsonify(resposta)