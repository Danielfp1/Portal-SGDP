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
from app.services.sistema_banco_de_dados.page_info.page_info import PATH_MUNICIPIOS_ANALITICO
from app.models.Municipio import Municipio
from app.models.CoordenacaoRegional import CoordenacaoRegional
from app.utils.pandas_utils import return_diff, diff_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém os dados do banco de dados."""
    return pd.read_sql("SELECT nome, coordenacao_regional_id FROM SGDP_MUNICIPIOS", db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos da fonte de dados."""
    df = pd.read_csv(PATH_MUNICIPIOS_ANALITICO, dtype="str")

    # Substitui o nome da coordenação regional pelo ID
    coordenacoes_regionais = CoordenacaoRegional.query.all()
    df['coordenacao_regional_id'] = df['coordenacao_regional'].apply(lambda x: [coordenacao.id for coordenacao in coordenacoes_regionais if coordenacao.nome == x][0])
    df['coordenacao_regional_id'] = df['coordenacao_regional_id'].astype(str)
    df = df.drop(columns=['coordenacao_regional'])

    return df


def _calcular_diferencas(df_banco: pd.DataFrame, df_analitico: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_analitico (pd.DataFrame): DataFrame com os dados extraídos do analítico.
    """

    # Retorna as diferenças entre os DataFrames
    diff = return_diff(df_banco, df_analitico, ["nome", "coordenacao_regional_id"], ("banco", "analitico"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os dados no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o cargo ainda não existe no banco de dados
        if row.source == "analitico":

            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Municipio:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Municipio: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Municipio(nome=row.nome, coordenacao_regional_id=row.coordenacao_regional_id)


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_municipios():
    """
    Função para atualizar os grupos de rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de municípios.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências de municípios.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)

    logging.info("Atualização dos municípios finalizada.")
    return {
        "html": diff_to_html(diff, ("banco", "analitico")),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }