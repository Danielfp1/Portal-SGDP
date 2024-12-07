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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_RUBRICAS_GRUPOS
from app.models.base.RubricaGrupo import RubricaGrupo
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_rubricas_grupos_banco():
    """Obtém os grupos de rubricas do banco de dados."""
    query = str(RubricaGrupo.query.statement)
    return pd.read_sql(query, db.engine, dtype="str")


def _obter_rubricas_grupos_rhnet():
    """Obtém os grupos de rubricas extraídos do RHNet."""
    return pd.read_excel(PATH_RUBRICAS_GRUPOS, dtype="str")


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os grupos de rubricas no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Lista para armazenar os novos registros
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
    diff = return_updates(df_banco, df_rhnet, "id", ["descricao"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> RubricaGrupo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        RubricaGrupo: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return RubricaGrupo(id=row.id, descricao=row.descricao_rhnet)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    grupo_de_rubrica = RubricaGrupo.query.get(row.id)

    # Atualiza o registro
    grupo_de_rubrica.descricao = row.descricao_rhnet


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "descricao_rhnet"] = row.descricao_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_rubricas_grupos():
    """
    Função para atualizar os grupos de rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de grupos de rubricas.")
    df_banco = _obter_rubricas_grupos_banco()
    df_rhnet = _obter_rubricas_grupos_rhnet()

    logging.info("Corrigindo as inconsistências de grupos de rubricas.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_RUBRICAS_GRUPOS")

    logging.info("Atualização dos grupos de rubricas finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }