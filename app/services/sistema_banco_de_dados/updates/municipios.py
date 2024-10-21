import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.preprocessing.preprocessar_analitico import relative_path_muncipios

from app.models.Municipio import Municipio
from app.models.CoordenacaoRegional import CoordenacaoRegional

from app.utils.pandas_utils import return_diff, diff_to_html

def _obter_dados_banco():
    """Obtém os dados do banco de dados."""
    return pd.read_sql("SELECT nome, coordenacao_regional_id FROM SGDP_MUNICIPIOS", db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos da fonte de dados."""
    df = pd.read_csv(relative_path_muncipios, dtype="str")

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

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o cargo ainda não existe no banco de dados
        if row.source == "analitico":
            municipio = Municipio(nome=row.nome, coordenacao_regional_id=row.coordenacao_regional_id)
            db.session.add(municipio)

    # Envia as alterações para o banco de dados
    db.session.commit()


def atualizar_municipios():
    """
    Função para atualizar os grupos de rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os cargos do banco de dados.")
    df_banco = _obter_dados_banco()

    logging.info("Obtendo os cargos extraídos do RHNet.")
    df_rhnet = _obter_dados_datasource()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_rhnet)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_dados(diff)

    logging.info("Atualização dos cargos finalizada.")
    return {"html": diff_to_html(diff, ("banco", "analitico"))}