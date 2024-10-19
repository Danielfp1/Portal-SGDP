import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import relative_path

from app.models.Funcao import Funcao

def get_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        list: Lista de dicionários com as funções.
    """

    # Obtém as funções do banco de dados
    df_banco = pd.read_sql("SELECT id, descricao, classificacao, data_inicio_da_vigencia, data_fim_da_vigencia FROM SGDP_FUNCOES;", con=db.engine, dtype="str")

    # Obtém as funções extraídas da modulação
    df_modulacao = pd.read_excel(relative_path, dtype="str")