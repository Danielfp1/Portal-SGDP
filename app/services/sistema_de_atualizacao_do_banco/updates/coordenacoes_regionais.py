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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_COORDENACOES_REGIONAIS_ANALITICO
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém os dados do banco de dados."""
    query = str(CoordenacaoRegional.query.statement)
    return pd.read_sql(query, db.engine, dtype="str")

MAPA_CRE = {
    "CRE-ÁGUAS LINDAS": "CRE-ÁGUAS LINDAS DE GOIÁS",
    "CRE-PALMEIRAS": "CRE-PALMEIRAS DE GOIÁS",
    "CRE-PLANALTINA": "CRE-PLANALTINA DE GOIÁS",
    "CRE-SANTA HELENA": "CRE-SANTA HELENA DE GOIÁS",
}

def _obter_dados_datasource():
    """Obtém os dados extraídos da fonte de dados."""
    df = pd.read_excel(PATH_COORDENACOES_REGIONAIS_ANALITICO, dtype="str")
    df["nome"] = df["nome"].replace(MAPA_CRE)
    return df.drop_duplicates(subset=["nome"])


def _calcular_diferencas(df_banco: pd.DataFrame, df_analitico: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.

    Args:
        df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
        df_analitico (pd.DataFrame): DataFrame com os dados extraídos do analítico.
    """

    # Retorna as diferenças entre os DataFrames
    diff = return_diff(df_banco, df_analitico, ["nome"], ("banco", "analitico"))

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
    for row in diff.itertuples():

        # Verifica se o cargo ainda não existe no banco de dados
        if row.source == "analitico":
            
            # Adiciona um novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        else:
                
            # Verifica o registro
            _verificar_registro(row, diff)



    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> CoordenacaoRegional:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        CoordenacaoRegional: Novo registro a ser adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return CoordenacaoRegional(nome=row.nome)


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "nome_modulacao"] = row.nome_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_coordenacoes_regionais():
    """
    Função para atualizar os grupos de rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados das coordenações regionais.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências das coordenações regionais.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_COORDENACOES_REGIONAIS")
    
    logging.info("Atualização das coordenações regionais finalizada.")
    return {
        "html": diff_to_html(diff, ["nome"], ("banco", "analitico")),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }