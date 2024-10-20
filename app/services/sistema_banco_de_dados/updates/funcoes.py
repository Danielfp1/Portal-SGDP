import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import relative_path

from app.models.Funcao import Funcao

from app.utils.pandas_utils import retornar_atualizacoes, convert_diff_to_html

def _obter_funcoes_banco():
    """Obtém as funções do banco de dados."""
    query = "SELECT id, descricao, classificacao, data_inicio_da_vigencia, data_fim_da_vigencia FROM SGDP_FUNCOES;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_funcoes_modulacao():
    """Obtém as funções extraídas da modulação."""
    return pd.read_excel(relative_path, dtype="str")


def _atualizar_funcoes(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            funcao = Funcao(
                id=row.id,
                descricao=row.descricao_modulacao,
                classificacao=row.classificacao_modulacao,
                data_inicio_da_vigencia=row.data_inicio_da_vigencia_modulacao,
                data_fim_da_vigencia=row.data_fim_da_vigencia_modulacao,
            )
            db.session.add(funcao)

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            funcao = Funcao.query.get(row.id)
            funcao.descricao = row.descricao_modulacao
            funcao.classificacao = row.classificacao_modulacao
            funcao.data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao
            funcao.data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco, df_modulacao):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = retornar_atualizacoes(df_banco, df_modulacao, "id", ["descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], ("_banco", "_modulacao"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def atualizar_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo as funções do banco de dados.")
    df_banco = _obter_funcoes_banco()

    logging.info("Obtendo as funções extraídas da modulação.")
    df_modulacao = _obter_funcoes_modulacao()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_modulacao)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_funcoes(diff)

    logging.info("Atualização das funções finalizada.")
    return {"html": convert_diff_to_html(diff, "id", ("_banco", "_modulacao"), ["id", "descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], "merge")}