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

# from app.services.sistema_banco_de_dados.page_info.page_info import (
#     RELATIVE_PATH
# )

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_declaracoes = Blueprint('sistema_declaracoes', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

# @sistema_declaracoes.route("/")
# @login_required
# @acesso_requerido(sistema="Banco de dados", nivel_minimo="Desenvolvedor")
# def home():
#     """
#     Rota para a página principal do sistema de banco de dados.

#     - / (GET) - Redireciona para a rota /webscraping

#     Returns:
#         redirect: Redireciona para a rota /webscraping
#     """

#     # Procura a data da última modificação do arquivo em WEBSCRAPING_INFO e PREPROCESSING_INFO
#     for info in WEBSCRAPING_INFO + PREPROCESSING_INFO:
#         if os.path.exists(info["path"]):
#             info["ultima_atualizacao"] = datetime.fromtimestamp(os.path.getmtime(info["path"])).strftime("%d/%m/%Y %H:%M:%S")
#         else:
#             info["ultima_atualizacao"] = "Não encontrado."

#     # Procura a data da última atualização de cada tabela
#     for info in ATUALIZACOES_DIARIAS + ATUALIZACOES_FECHAMENTO:
#         atualizacao = Atualizacao.query.filter_by(tabela=info["tabela"]).first()
#         if atualizacao:
#             info["ultima_atualizacao"] = atualizacao.ultima_atualizacao.strftime("%d/%m/%Y %H:%M:%S")
#         else:
#             info["ultima_atualizacao"] = "Não encontrado."

#     # Renderiza a página
#     return render_template("sistema_banco_de_dados/home.html", webscraping=WEBSCRAPING_INFO, preprocessing=PREPROCESSING_INFO, atualizacoes_diarias=ATUALIZACOES_DIARIAS, atualizacoes_fechamento=ATUALIZACOES_FECHAMENTO)