from flask import Blueprint, request
from flask import jsonify
from flask import redirect
from flask import render_template
from flask import url_for
from flask_login import login_required

from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_webscraping_info
from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_update_info
from app.services.sistema_banco_de_dados.page_info.sistema_banco_de_dados import get_preprocessing_info

from app.services.sistema_banco_de_dados.webscraping.buscar_analitico import buscar_analitico               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import buscar_cargos                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_escola_estrutura import buscar_escola_estrutura # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_folha import buscar_folha                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import buscar_funcoes                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_rubricas import buscar_rubricas                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_unidades import buscar_unidades                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_analitico import preprocessar_analitico # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_folha import preprocessar_folha         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()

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

    # Obtém alguns dados de cada tabela do banco de dados
    webscraping = get_webscraping_info()
    preprocessing = get_preprocessing_info()
    updates = get_update_info()

    return render_template("sistema_banco_de_dados/home.html", webscraping=webscraping, preprocessing=preprocessing, updates=updates)


@sistema_banco_de_dados.route("/service", methods=["POST"])
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
def get_service():
    """
    Rota para executar as funções chamadas pelo frontend.

    - /service (POST) - Executa a função passada no corpo da requisição.

    Returns:
        jsonify: Retorna a resposta da função executada.
    """

    # Obtém o corpo da requisição
    body = request.json

    # Obtém a função a ser executada
    action = body.get("action")

    # Executa a função
    resposta = eval(action)

    # Retorna a resposta
    return jsonify(resposta)