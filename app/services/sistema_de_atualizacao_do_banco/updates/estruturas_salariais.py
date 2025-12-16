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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_ESTRUTURAS_SALARIAIS
from app.models.sistema_de_aposentadoria.EstruturaSalarial import EstruturaSalarial
from app.models.base.Referencia import Referencia
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_estruturas_salariais_banco():
    """Obtém os cargos do banco de dados."""
    
    # Cria a query
    query = (EstruturaSalarial.query
        .with_entities(
            EstruturaSalarial.cargo_id,
            EstruturaSalarial.letra,
            EstruturaSalarial.vencimento))
    
    # Converte a query para um DataFrame
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")
    
    # Adiciona a fonte dos dados
    df['source'] = 'banco'

    # Retorna o DataFrame
    return df


def _obter_estruturas_salariais_rhnet():
    """Obtém os cargos extraídos do RHNet."""
    
    # Lê o arquivo Excel com os dados do RHNet
    df = pd.read_excel(PATH_ESTRUTURAS_SALARIAIS, dtype="str")
    
    # Formata os dados
    df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')
    df['letra'] = df['letra'].str.split(':').str[1]

    # Adiciona a fonte dos dados
    df['source'] = 'rhnet'

    # Retorna o DataFrame
    return df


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
    diff = return_updates(df_banco, df_rhnet, "cargo_id", ["letra", "vencimento"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> EstruturaSalarial:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Cargo: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return EstruturaSalarial(
        cargo_id=row.cargo_id,
        letra=row.letra_rhnet,
        vencimento=row.vencimento_rhnet)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    estrutura_salarial = EstruturaSalarial.query.filter(EstruturaSalarial.cargo_id == row.cargo_id).first()
    
    # Atualiza o registro
    estrutura_salarial.letra = row.letra_rhnet
    estrutura_salarial.vencimento = row.vencimento_rhnet


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada.
    """
    
    pass


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_estruturas_salariais():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados das estruturas salariais.")
    df_banco = _obter_estruturas_salariais_banco()
    df_rhnet = _obter_estruturas_salariais_rhnet()

    logging.info("Corrigindo as inconsistências das estruturas salariais.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_SISTEMA_APOSENTADORIA_ESTRUTURAS_SALARIAIS")
    
    logging.info("Atualização das estruturas salariais finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}