# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import datetime

# Imports de terceiros
from flask import Blueprint, request
from flask import jsonify
from flask import render_template
from flask_login import login_required

# Imports locais
from app.config.acessos import acesso_requerido
from app.models.Atualizacao import Atualizacao

from app.services.sistema_banco_de_dados.page_info.page_info import (
    WEBSCRAPING_INFO,
    PREPROCESSING_INFO,
    ATUALIZACOES_DIARIAS
)

from app.services.sistema_banco_de_dados.webscraping.buscar_analitico import buscar_analitico                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import buscar_cargos                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_escola_estrutura import buscar_escola_estrutura     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_folha import buscar_folha                           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import buscar_funcoes                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_rubricas import buscar_rubricas                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_unidades import buscar_unidades                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.webscraping.buscar_referencias import buscar_referencias               # Aparece como não utilizado, mas é utilizado na função webscrap_resource with eval()
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_analitico import preprocessar_analitico     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_folha import preprocessar_folha             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.funcoes import atualizar_funcoes                               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.cargos_grupos import atualizar_cargos_grupos                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.cargos import atualizar_cargos                                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.rubricas_grupos import atualizar_rubricas_grupos               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.rubricas import atualizar_rubricas                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.coordenacoes_regionais import atualizar_coordenacoes_regionais # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.municipios import atualizar_municipios                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.servidores import atualizar_servidores                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.vinculos import atualizar_vinculos                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.vinculos_sem_vinculos import atualizar_sem_vinculos           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.unidades import atualizar_unidades                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.modulacoes import atualizar_modulacoes                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.aulas import atualizar_aulas                                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.referencias import atualizar_referencias                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.rubricas_vinculos import atualizar_rubricas_vinculos           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.rubricas_sem_vinculos import atualizar_rubricas_sem_vinculo    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_banco_de_dados.updates.modulacoes_sem_vinculo import atualizar_modulacoes_sem_vinculo # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()


################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_banco_de_dados = Blueprint('sistema_banco_de_dados', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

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

    # Procura a data da última modificação do arquivo em WEBSCRAPING_INFO e PREPROCESSING_INFO
    for info in WEBSCRAPING_INFO + PREPROCESSING_INFO:
        if os.path.exists(info["path"]):
            info["ultima_atualizacao"] = datetime.fromtimestamp(os.path.getmtime(info["path"])).strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

    # Procura a data da última atualização de cada tabela
    for info in ATUALIZACOES_DIARIAS:
        atualizacao = Atualizacao.query.filter_by(tabela=info["tabela"]).first()
        if atualizacao:
            info["ultima_atualizacao"] = atualizacao.ultima_atualizacao.strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

    # Renderiza a página
    return render_template("sistema_banco_de_dados/home.html", webscraping=WEBSCRAPING_INFO, preprocessing=PREPROCESSING_INFO, atualizacoes_diarias=ATUALIZACOES_DIARIAS)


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