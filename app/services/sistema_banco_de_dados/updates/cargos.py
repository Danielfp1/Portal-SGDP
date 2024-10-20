import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import relative_path_cargos

from app.models.Cargo import Cargo

from app.utils.pandas_utils import retornar_atualizacoes, convert_diff_to_html

def _obter_cargos_banco():
    """Obtém os cargos do banco de dados."""
    query = "SELECT id, descricao, cargos_grupos_id, estrutura_salarial, jornada_de_trabalho, simbolo, data_de_extincao FROM SGDP_CARGOS;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_cargos_rhnet():
    """Obtém os cargos extraídos do RHNet."""
    return pd.read_excel(relative_path_cargos, dtype="str")


def _atualizar_grupos_de_cargos(diff: pd.DataFrame):
    """
    Atualiza os cargos no banco de dados de acordo com as diferenças.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            cargo = Cargo(
                id=row.id,
                descricao=row.descricao_rhnet,
                cargos_grupos_id=row.cargos_grupos_id_rhnet,
                estrutura_salarial=row.estrutura_salarial_rhnet,
                jornada_de_trabalho=row.jornada_de_trabalho_rhnet,
                simbolo=row.simbolo_rhnet,
                data_de_extincao=row.data_de_extincao_rhnet
            )
            db.session.add(cargo)

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            cargo = Cargo.query.get(row.id)
            cargo.descricao = row.descricao_rhnet
            cargo.cargos_grupos_id = row.cargos_grupos_id_rhnet
            cargo.estrutura_salarial = row.estrutura_salarial_rhnet
            cargo.jornada_de_trabalho = row.jornada_de_trabalho_rhnet
            cargo.simbolo = row.simbolo_rhnet
            cargo.data_de_extincao = row.data_de_extincao_rhnet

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
    diff = retornar_atualizacoes(df_banco, df_rhnet, "id", ["descricao", "cargos_grupos_id", "estrutura_salarial", "jornada_de_trabalho", "simbolo", "data_de_extincao"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def atualizar_cargos():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os cargos do banco de dados.")
    df_banco = _obter_cargos_banco()

    logging.info("Obtendo os cargos extraídos do RHNet.")
    df_rhnet = _obter_cargos_rhnet()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_rhnet)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_grupos_de_cargos(diff)

    logging.info("Atualização dos cargos finalizada.")
    return {"html": convert_diff_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao", "cargos_grupos_id", "estrutura_salarial", "jornada_de_trabalho", "simbolo", "data_de_extincao"], "merge")}