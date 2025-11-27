# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime, date

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS
from app.models.base.Cargo import Cargo
from app.utils.db_utils import set_ultima_atualizacao, get_ultima_atualizacao_date, get_ultima_atualizacao_datetime
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_cargos_banco():
    """Obtém os cargos do banco de dados."""
    query = str(Cargo.query.statement)
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_cargos_rhnet():
    """Obtém os cargos extraídos do RHNet."""
    return pd.read_excel(PATH_CARGOS, dtype="str")


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os cargos no banco de dados de acordo com as diferenças.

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
    diff = return_updates(df_banco, df_rhnet, "id", ["descricao", "cargos_grupos_id", "estrutura_salarial", "jornada_de_trabalho", "simbolo", "data_de_extincao"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> Cargo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Cargo: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Cargo(
        id=row.id,
        descricao=row.descricao_rhnet,
        cargos_grupos_id=row.cargos_grupos_id_rhnet,
        estrutura_salarial=row.estrutura_salarial_rhnet,
        jornada_de_trabalho=row.jornada_de_trabalho_rhnet,
        simbolo=row.simbolo_rhnet,
        data_de_extincao=row.data_de_extincao_rhnet
    )


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    cargo = Cargo.query.get(row.id)

    # Atualiza o registro
    cargo.descricao = row.descricao_rhnet
    cargo.cargos_grupos_id = row.cargos_grupos_id_rhnet
    cargo.estrutura_salarial = row.estrutura_salarial_rhnet
    cargo.jornada_de_trabalho = row.jornada_de_trabalho_rhnet
    cargo.simbolo = row.simbolo_rhnet
    cargo.data_de_extincao = row.data_de_extincao_rhnet


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "descricao_rhnet"] = row.descricao_banco
    df.loc[row.Index, "cargos_grupos_id_rhnet"] = row.cargos_grupos_id_banco
    df.loc[row.Index, "estrutura_salarial_rhnet"] = row.estrutura_salarial_banco
    df.loc[row.Index, "jornada_de_trabalho_rhnet"] = row.jornada_de_trabalho_banco
    df.loc[row.Index, "simbolo_rhnet"] = row.simbolo_banco
    df.loc[row.Index, "data_de_extincao_rhnet"] = row.data_de_extincao_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_cargos():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    if get_ultima_atualizacao_date("SGDP_CARGOS") == date.today():
        return {"ultima_atualizacao": get_ultima_atualizacao_datetime("SGDP_CARGOS")}

    logging.info("Carregando dados dos cargos.")
    df_banco = _obter_cargos_banco()
    df_rhnet = _obter_cargos_rhnet()

    logging.info("Corrigindo as inconsistências dos cargos.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_CARGOS")
    
    logging.info("Atualização dos cargos finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_rhnet"), ["id", "descricao", "cargos_grupos_id", "estrutura_salarial", "jornada_de_trabalho", "simbolo", "data_de_extincao"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }