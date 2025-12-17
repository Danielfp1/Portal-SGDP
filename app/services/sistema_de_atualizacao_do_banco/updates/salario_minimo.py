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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_SALARIO_MINIMO
from app.models.sistema_de_aposentadoria.SalarioMinimo import SalarioMinimo
from app.models.base.Referencia import Referencia
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_salarios_minimos_banco():
    """Obtém os cargos do banco de dados."""
    
    pass
    # # Cria a query
    # query = (SalarioMinimo.query
    #     .with_entities(
    #         Referencia.ano,
    #         Referencia.mes,
    #         SalarioMinimo.vencimento)
    #     .join(Referencia, SalarioMinimo.referencia_id == Referencia.id))
    
    # # Converte a query para um DataFrame
    # df = pd.read_sql(query.statement, con=db.engine, dtype="str")
    
    # # Adiciona a fonte dos dados
    # df['source'] = 'banco'

    # # Retorna o DataFrame
    # return df


def _obter_salarios_minimos_rhnet():
    """Obtém os cargos extraídos do RHNet."""
    
    # Lê o arquivo Excel com os dados do RHNet
    df = pd.read_excel(PATH_SALARIO_MINIMO, dtype="str")
    
    # Formata os dados
    df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')
    # df['letra'] = df['letra'].str.split(':').str[1]

    # # Adiciona a fonte dos dados
    # df['source'] = 'rhnet'

    # Retorna o DataFrame
    return df


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os cargos no banco de dados de acordo com as diferenças.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """
    
    _atualizar_registro(diff.iloc[0])

    # # Lista para armazenar os novos registros
    # novos_registros = []

    # # Itera sobre as diferenças
    # for row in diff.itertuples():

    #     # Verifica se o cargo ainda não existe no banco de dados
    #     if row.merge == "right_only":

    #         # Adiciona o novo registro à lista
    #         novos_registros.append(_adicionar_novo_registro(row))

    #     # Verifica se o cargo já existe no banco de dados, mas foi modificado
    #     elif row.merge == "both":
            
    #         # Atualiza o registro
    #         _atualizar_registro(row)

    #     else:

    #         # Verifica o registro
    #         _verificar_registro(row, diff)

    # # Adiciona os novos registros ao banco de dados
    # db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco: pd.DataFrame, df_rhnet: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_rhnet (pd.DataFrame): DataFrame com os dados extraídos do RHNet.
    """
    
    pass

    # # Retorna as diferenças entre os DataFrames
    # diff = return_updates(df_banco, df_rhnet, "cargo_id", ["letra", "vencimento"], ("_banco", "_rhnet"))

    # # Substitui os valores nulos por None
    # diff = diff.replace({pd.NA: None, '': None, "-": None})

    # # Renomeia a coluna _merge para merge
    # diff = diff.rename(columns={"_merge": "merge"})

    # # Retorna as diferenças
    # return diff


def _adicionar_novo_registro(row: pd.Series) -> SalarioMinimo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Cargo: Novo registro adicionado ao banco de dados.
    """

    pass

    # # Cria e retorna o novo registro
    # return SalarioMinimo(
    #     cargo_id=row.cargo_id,
    #     letra=row.letra_rhnet,
    #     vencimento=row.vencimento_rhnet)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    salario_minimo = SalarioMinimo.query.first()
    
    # Atualiza o registro
    salario_minimo.vencimento = row.vencimento


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada.
    """
    
    pass


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_salario_minimo():
    """
    Função para atualização dos salários mínimos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados dos salários mínimos.")
    # df_banco = _obter_salarios_minimos_banco()
    df_rhnet = _obter_salarios_minimos_rhnet()

    logging.info("Corrigindo as inconsistências dos salários mínimos.")
    # diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(df_rhnet)
    set_ultima_atualizacao("SGDP_SISTEMA_APOSENTADORIA_SALARIOS_MINIMOS")
    
    logging.info("Atualização dos salários mínimos finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}