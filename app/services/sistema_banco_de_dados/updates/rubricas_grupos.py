import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_rubricas import relative_path_grupos_de_rubricas

from app.models.RubricaGrupo import RubricaGrupo

from app.utils.pandas_utils import retornar_atualizacoes, convert_diff_to_html

def _obter_rubricas_grupos_banco():
    """Obtém os grupos de rubricas do banco de dados."""
    return pd.read_sql("SELECT id, descricao FROM SGDP_RUBRICAS_GRUPOS", db.engine, dtype="str")


def _obter_rubricas_grupos_rhnet():
    """Obtém os grupos de rubricas extraídos do RHNet."""
    return pd.read_excel(relative_path_grupos_de_rubricas, dtype="str")


def _atualizar_rubricas_grupos(diff: pd.DataFrame):
    """
    Atualiza os grupos de rubricas no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            grupo_de_rubrica = RubricaGrupo(id=row.id, descricao=row.descricao_rhnet)
            db.session.add(grupo_de_rubrica)

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            grupo_de_rubrica = RubricaGrupo.query.get(row.id)
            grupo_de_rubrica.descricao = row.descricao_rhnet

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco: pd.DataFrame, df_rhnet: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_rhnet (pd.DataFrame): DataFrame com os dados extraídos do RHNet.
    """

    # Retorna as diferenças entre os DataFrames
    diff = retornar_atualizacoes(df_banco, df_rhnet, "id", ["descricao"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def atualizar_rubricas_grupos():
    """
    Função para atualizar os grupos de rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os cargos do banco de dados.")
    df_banco = _obter_rubricas_grupos_banco()

    logging.info("Obtendo os cargos extraídos do RHNet.")
    df_rhnet = _obter_rubricas_grupos_rhnet()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_rhnet)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_rubricas_grupos(diff)

    logging.info("Atualização dos cargos finalizada.")
    return {"html": convert_diff_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao"], "merge")}