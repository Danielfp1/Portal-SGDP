import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import relative_path_grupos_de_cargos

from app.models.CargoGrupo import CargoGrupo

from app.utils.pandas_utils import retornar_atualizacoes, convert_diff_to_html

def _obter_cargos_grupos_banco():
    """Obtém os grupos de cargos do banco de dados."""
    query = "SELECT id, descricao, tipo, categoria_trabalhador, unidade_de_pagamento, tipo_de_contrato_de_trabalho, regime_previdencia, status FROM SGDP_CARGOS_GRUPOS;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_cargos_grupos_rhnet():
    """Obtém os grupos de cargos extraídos do RHNet."""
    return pd.read_excel(relative_path_grupos_de_cargos, dtype="str")


def _atualizar_grupos_de_cargos(diff: pd.DataFrame):
    """
    Atualiza os grupos de cargos no banco de dados de acordo com as diferenças.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o grupo de cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            grupo_de_cargo = CargoGrupo(
                id=row.id,
                descricao=row.descricao_rhnet,
                tipo=row.tipo_rhnet,
                categoria_trabalhador=row.categoria_trabalhador_rhnet,
                unidade_de_pagamento=row.unidade_de_pagamento_rhnet,
                tipo_de_contrato_de_trabalho=row.tipo_de_contrato_de_trabalho_rhnet,
                regime_previdencia=row.regime_previdencia_rhnet,
                status=row.status_rhnet,
            )
            db.session.add(grupo_de_cargo)

        # Verifica se o grupo de cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            grupo_de_cargo = CargoGrupo.query.get(row.id)
            grupo_de_cargo.descricao = row.descricao_rhnet
            grupo_de_cargo.tipo = row.tipo_rhnet
            grupo_de_cargo.categoria_trabalhador = row.categoria_trabalhador_rhnet
            grupo_de_cargo.unidade_de_pagamento = row.unidade_de_pagamento_rhnet
            grupo_de_cargo.tipo_de_contrato_de_trabalho = row.tipo_de_contrato_de_trabalho_rhnet
            grupo_de_cargo.regime_previdencia = row.regime_previdencia_rhnet
            grupo_de_cargo.status = row.status_rhnet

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
    diff = retornar_atualizacoes(df_banco, df_rhnet, "id", ["descricao", "tipo", "categoria_trabalhador", "unidade_de_pagamento", "tipo_de_contrato_de_trabalho", "regime_previdencia", "status"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def atualizar_cargos_grupos():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os grupos de cargos do banco de dados.")
    df_banco = _obter_cargos_grupos_banco()

    logging.info("Obtendo os grupos de cargos extraídos do RHNet.")
    df_rhnet = _obter_cargos_grupos_rhnet()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_rhnet)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_grupos_de_cargos(diff)

    logging.info("Atualização dos grupos de cargos finalizada.")
    return {"html": convert_diff_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao", "tipo", "categoria_trabalhador", "unidade_de_pagamento", "tipo_de_contrato_de_trabalho", "regime_previdencia", "status"], "merge")}