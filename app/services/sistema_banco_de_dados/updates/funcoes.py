# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.services.sistema_banco_de_dados.page_info.page_info import PATH_FUNCOES
from app.models.Funcao import Funcao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_funcoes_banco():
    """Obtém as funções do banco de dados."""
    query = "SELECT id, descricao, classificacao, data_inicio_da_vigencia, data_fim_da_vigencia FROM SGDP_FUNCOES;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_funcoes_modulacao():
    """Obtém as funções extraídas da modulação."""
    return pd.read_excel(PATH_FUNCOES, dtype="str")


def _atualizar_funcoes(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)
            
    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco, df_modulacao):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_modulacao, "id", ["descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], ("_banco", "_modulacao"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> Funcao:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Funcao: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Funcao(
        id=row.id,
        descricao=row.descricao_modulacao,
        classificacao=row.classificacao_modulacao,
        data_inicio_da_vigencia=row.data_inicio_da_vigencia_modulacao,
        data_fim_da_vigencia=row.data_fim_da_vigencia_modulacao,
    )


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    funcao = Funcao.query.get(row.id)

    # Atualiza o registro
    funcao.descricao = row.descricao_modulacao
    funcao.classificacao = row.classificacao_modulacao
    funcao.data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao
    funcao.data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao
    

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de funções.")
    df_banco = _obter_funcoes_banco()
    df_modulacao = _obter_funcoes_modulacao()

    logging.info("Corrigindo as inconsistências de funções.")
    diff = _calcular_diferencas(df_banco, df_modulacao)
    _atualizar_funcoes(diff)

    logging.info("Atualização das funções finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_modulacao"), ["id", "descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }