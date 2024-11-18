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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_MUNICIPIOS_ANALITICO
from app.models.base.Municipio import Municipio
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém os dados do banco de dados."""

    query = """
        SELECT
            SGDP_MUNICIPIOS.nome,
            SGDP_COORDENACOES_REGIONAIS.nome as coordenacao_regional
        FROM
            SGDP_MUNICIPIOS
        LEFT JOIN
            SGDP_COORDENACOES_REGIONAIS ON SGDP_MUNICIPIOS.coordenacao_regional_id = SGDP_COORDENACOES_REGIONAIS.id;        
        """

    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos da fonte de dados."""
    return pd.read_excel(PATH_MUNICIPIOS_ANALITICO, dtype="str")


def _calcular_diferencas(df_banco: pd.DataFrame, df_analitico: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_analitico (pd.DataFrame): DataFrame com os dados extraídos do analítico.
    """

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_analitico, "nome", ["coordenacao_regional"], ("_banco", "_analitico"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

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
    for row in diff.itertuples():

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":

            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
                
            # Atualiza o registro
            _atualizar_registro(row)
        
        # Verifica se o cargo já existe no banco de dados, mas sumiu do analítico
        else:

            # Verifica o registro
            _verificar_registro(row, diff)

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

    # Busca a chave estrangeira da coordenacao regional
    coordenacao_regional = CoordenacaoRegional.query.filter(CoordenacaoRegional.nome == row.coordenacao_regional_analitico).first()

    # Cria e retorna o novo registro
    return Municipio(nome=row.nome, coordenacao_regional_id=coordenacao_regional.id)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    municipio = Municipio.query.filter_by(nome=row.nome_banco).first()

    # Busca a chave estrangeira da coordenacao regional
    coordenacao_regional = CoordenacaoRegional.query.filter(CoordenacaoRegional.nome == row.coordenacao_regional_analitico).first()

    # Atualiza os dados do registro
    municipio.coordenacao_regional_id = coordenacao_regional.id


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "nome_analitico"] = row.nome_banco
    df.loc[row.Index, "coordenacao_regional_analitico"] = row.coordenacao_regional_banco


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
    set_ultima_atualizacao("SGDP_MUNICIPIOS")
    
    logging.info("Atualização dos municípios finalizada.")
    return {
        "html": update_to_html(diff, "nome", ("_banco", "_analitico"), ["nome", "coordenacao_regional"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }