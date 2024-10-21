import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_rubricas import relative_path_rubricas

from app.models.Rubrica import Rubrica

from app.utils.pandas_utils import retornar_atualizacoes, convert_diff_to_html

def _obter_rubricas_banco():
    """Obtém as rubricas do banco de dados."""
    return pd.read_sql("SELECT id, grupo_rubricas_id, nome_abreviado, classe, tipo, data_inclusao, status FROM SGDP_RUBRICAS", db.engine, dtype="str")


def _obter_rubricas_rhnet():
    """Obtém as rubricas extraídas do RHNet."""
    return pd.read_excel(relative_path_rubricas, dtype="str")


def _atualizar_rubricas(diff: pd.DataFrame):
    """
    Atualiza as rubricas no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            rubrica = Rubrica(
                id=row.id,
                grupo_rubricas_id=row.grupo_rubricas_id_rhnet,
                nome_abreviado=row.nome_abreviado_rhnet,
                classe=row.classe_rhnet,
                tipo=row.tipo_rhnet,
                data_inclusao=row.data_inclusao_rhnet,
                status=row.status_rhnet
            )
            db.session.add(rubrica)

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            rubrica = Rubrica.query.get(row.id)
            rubrica.grupo_rubricas_id = row.grupo_rubricas_id_rhnet
            rubrica.nome_abreviado = row.nome_abreviado_rhnet
            rubrica.classe = row.classe_rhnet
            rubrica.tipo = row.tipo_rhnet
            rubrica.data_inclusao = row.data_inclusao_rhnet
            rubrica.status = row.status_rhnet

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
    diff = retornar_atualizacoes(df_banco, df_rhnet, "id", ["grupo_rubricas_id", "nome_abreviado", "classe", "tipo", "data_inclusao", "status"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def atualizar_rubricas():
    """
    Função para obter as rubricas do banco de dados e do RHNet, calcular as diferenças e atualizar as rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os cargos do banco de dados.")
    df_banco = _obter_rubricas_banco()

    logging.info("Obtendo os cargos extraídos do RHNet.")
    df_rhnet = _obter_rubricas_rhnet()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_rhnet)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_rubricas(diff)

    logging.info("Atualização dos cargos finalizada.")
    return {"html": convert_diff_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "grupo_rubricas_id", "nome_abreviado", "classe", "tipo", "data_inclusao", "status"], "merge")}