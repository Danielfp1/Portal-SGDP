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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_RUBRICAS
from app.models.base.Rubrica import Rubrica
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_rubricas_banco():
    """Obtém as rubricas do banco de dados."""
    return pd.read_sql("SELECT id, grupo_rubricas_id, nome_abreviado, classe, tipo, data_inclusao, status FROM SGDP_RUBRICAS", db.engine, dtype="str")


def _obter_rubricas_rhnet():
    """Obtém as rubricas extraídas do RHNet."""
    return pd.read_excel(PATH_RUBRICAS, dtype="str")


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza as rubricas no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Cria uma lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se o cargo já existe no banco de dados, mas sumiu do RHNet
        else:

            # Verifica o registro
            _verificar_registro(row, diff)

    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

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
    diff = return_updates(df_banco, df_rhnet, "id", ["grupo_rubricas_id", "nome_abreviado", "classe", "tipo", "data_inclusao", "status"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> Rubrica:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Rubrica: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Rubrica(
        id=row.id,
        grupo_rubricas_id=row.grupo_rubricas_id_rhnet,
        nome_abreviado=row.nome_abreviado_rhnet,
        classe=row.classe_rhnet,
        tipo=row.tipo_rhnet,
        data_inclusao=row.data_inclusao_rhnet,
        status=row.status_rhnet
    )


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    rubrica = Rubrica.query.get(row.id)

    # Atualiza o registro
    rubrica.grupo_rubricas_id = row.grupo_rubricas_id_rhnet
    rubrica.nome_abreviado = row.nome_abreviado_rhnet
    rubrica.classe = row.classe_rhnet
    rubrica.tipo = row.tipo_rhnet
    rubrica.data_inclusao = row.data_inclusao_rhnet
    rubrica.status = row.status_rhnet


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "grupo_rubricas_id_rhnet"] = row.grupo_rubricas_id_banco
    df.loc[row.Index, "nome_abreviado_rhnet"] = row.nome_abreviado_banco
    df.loc[row.Index, "classe_rhnet"] = row.classe_banco
    df.loc[row.Index, "tipo_rhnet"] = row.tipo_banco
    df.loc[row.Index, "data_inclusao_rhnet"] = row.data_inclusao_banco
    df.loc[row.Index, "status_rhnet"] = row.status_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_rubricas():
    """
    Função para obter as rubricas do banco de dados e do RHNet, calcular as diferenças e atualizar as rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de rubricas.")
    df_banco = _obter_rubricas_banco()
    df_rhnet = _obter_rubricas_rhnet()

    logging.info("Corrigindo as inconsistências de rubricas.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_RUBRICAS")

    logging.info("Atualização das rubricas finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "grupo_rubricas_id", "nome_abreviado", "classe", "tipo", "data_inclusao", "status"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }