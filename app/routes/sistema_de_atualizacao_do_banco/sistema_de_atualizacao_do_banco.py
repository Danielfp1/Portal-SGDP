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

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    WEBSCRAPING_INFO,
    PREPROCESSING_INFO,
    ATUALIZACOES_DIARIAS,
    ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS,
    VERIFICACOES_INFO,
)

from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_analitico import buscar_analitico                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_cargos import buscar_cargos                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_escola_estrutura import buscar_escola_estrutura     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_folha import buscar_folha                           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_funcoes import buscar_funcoes                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_rubricas import buscar_rubricas                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_unidades import buscar_unidades                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_referencias import buscar_referencias               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.preprocessing.preprocessar_analitico import preprocessar_analitico     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.preprocessing.preprocessar_folha import preprocessar_folha             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.funcoes import atualizar_funcoes                               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargos_grupos import atualizar_cargos_grupos                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargos import atualizar_cargos                                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_grupos import atualizar_rubricas_grupos               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas import atualizar_rubricas                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.coordenacoes_regionais import atualizar_coordenacoes_regionais # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.municipios import atualizar_municipios                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.servidores import atualizar_servidores                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.vinculos import atualizar_vinculos                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.vinculos_sem_vinculos import atualizar_sem_vinculos            # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.unidades import atualizar_unidades                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.modulacoes import atualizar_modulacoes                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.aulas import atualizar_aulas                                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.referencias import atualizar_referencias                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_vinculos import atualizar_rubricas_vinculos           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_sem_vinculos import atualizar_rubricas_sem_vinculo    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.modulacoes_sem_vinculo import atualizar_modulacoes_sem_vinculo # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.vinculos import verificar_vinculos                        # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.processo_seletivo import verificar_processo_seletivo      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.declaracoes import verificar_declaracoes                  # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()


################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atualizacao_do_banco_blueprint = Blueprint('sistema_de_atualizacao_do_banco', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_atualizacao_do_banco_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Atualização do Banco", descricao_nivel_minimo="Desenvolvedor")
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
    for info in ATUALIZACOES_DIARIAS + ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS + VERIFICACOES_INFO:
        atualizacao = Atualizacao.query.filter(Atualizacao.tabela == info["tabela"]).first()
        if atualizacao:
            info["ultima_atualizacao"] = atualizacao.atualizado_em.strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

    # Renderiza a página
    return render_template("sistema_de_atualizacao_do_banco/home.html", 
                           webscraping=WEBSCRAPING_INFO, 
                           preprocessing=PREPROCESSING_INFO, 
                           atualizacoes_diarias=ATUALIZACOES_DIARIAS, 
                           atualizacoes_diarias_outros_sistemas=ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS, 
                           verificacoes=VERIFICACOES_INFO)


@sistema_de_atualizacao_do_banco_blueprint.route("/service", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atualização do Banco", descricao_nivel_minimo="Desenvolvedor")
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