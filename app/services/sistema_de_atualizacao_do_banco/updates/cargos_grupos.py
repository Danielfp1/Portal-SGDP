# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_GRUPOS
from app.models.base.CargoGrupo import CargoGrupo
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_cargos_grupos_banco():
    """Obtém os grupos de cargos do banco de dados."""
    query = "SELECT id, descricao, tipo, categoria_trabalhador, unidade_de_pagamento, tipo_de_contrato_de_trabalho, regime_previdencia, status FROM SGDP_CARGOS_GRUPOS;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_cargos_grupos_rhnet():
    """Obtém os grupos de cargos extraídos do RHNet."""
    return pd.read_excel(PATH_CARGOS_GRUPOS, dtype="str")


def _calcular_diferencas(df_banco: pd.DataFrame, df_rhnet: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_rhnet (pd.DataFrame): DataFrame com os dados extraídos do RHNet.
    """

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_rhnet, "id", ["descricao", "tipo", "categoria_trabalhador", "unidade_de_pagamento", "tipo_de_contrato_de_trabalho", "regime_previdencia", "status"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os grupos de cargos no banco de dados de acordo com as diferenças.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Cria uma lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o grupo de cargo ainda não existe no banco de dados
        if row.merge == "right_only":

            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se o grupo de cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se o grupo de cargo já existe no banco de dados, mas sumiu do RHNet
        else:

            # Verifica o registro
            _verificar_registro(row, diff)

    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> CargoGrupo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        CargoGrupo: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return CargoGrupo(
        id=row.id,
        descricao=row.descricao_rhnet,
        tipo=row.tipo_rhnet,
        categoria_trabalhador=row.categoria_trabalhador_rhnet,
        unidade_de_pagamento=row.unidade_de_pagamento_rhnet,
        tipo_de_contrato_de_trabalho=row.tipo_de_contrato_de_trabalho_rhnet,
        regime_previdencia=row.regime_previdencia_rhnet,
        status=row.status_rhnet,
    )


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    grupo_de_cargo = CargoGrupo.query.get(row.id)

    # Atualiza os dados
    grupo_de_cargo.descricao = row.descricao_rhnet
    grupo_de_cargo.tipo = row.tipo_rhnet
    grupo_de_cargo.categoria_trabalhador = row.categoria_trabalhador_rhnet
    grupo_de_cargo.unidade_de_pagamento = row.unidade_de_pagamento_rhnet
    grupo_de_cargo.tipo_de_contrato_de_trabalho = row.tipo_de_contrato_de_trabalho_rhnet
    grupo_de_cargo.regime_previdencia = row.regime_previdencia_rhnet
    grupo_de_cargo.status = row.status_rhnet


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "descricao_rhnet"] = row.descricao_banco
    df.loc[row.Index, "tipo_rhnet"] = row.tipo_banco
    df.loc[row.Index, "categoria_trabalhador_rhnet"] = row.categoria_trabalhador_banco
    df.loc[row.Index, "unidade_de_pagamento_rhnet"] = row.unidade_de_pagamento_banco
    df.loc[row.Index, "tipo_de_contrato_de_trabalho_rhnet"] = row.tipo_de_contrato_de_trabalho_banco
    df.loc[row.Index, "regime_previdencia_rhnet"] = row.regime_previdencia_banco
    df.loc[row.Index, "status_rhnet"] = row.status_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_cargos_grupos():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de grupos de cargos.")
    df_banco = _obter_cargos_grupos_banco()
    df_rhnet = _obter_cargos_grupos_rhnet()

    logging.info("Corrigindo as inconsistências dos grupos de cargos.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_CARGOS_GRUPOS")
    
    logging.info("Atualização dos grupos de cargos finalizada.")
    return {
            "html": update_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao", "tipo", "categoria_trabalhador", "unidade_de_pagamento", "tipo_de_contrato_de_trabalho", "regime_previdencia", "status"], "merge"),
            "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }