# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.config.db import db
from app.models.Vinculo import Vinculo
from app.models.Modulacao import Modulacao
from app.models.Unidade import Unidade
from app.services.sistema_banco_de_dados.page_info.page_info import PATH_MODULACOES_ANALITICO
from app.utils.pandas_utils import return_diff, diff_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    query = """
        SELECT
            SGDP_MODULACOES.id,
            SGDP_VINCULOS.vinculo,
            SGDP_MODULACOES.funcao_id,
            SGDP_UNIDADES.mdl,
            SGDP_MODULACOES.carga_horaria,
            SGDP_MODULACOES.data_inicio,
            SGDP_MODULACOES.data_fim
        FROM
            SGDP_MODULACOES
        LEFT JOIN
            SGDP_VINCULOS ON SGDP_VINCULOS.id = SGDP_MODULACOES.vinculo_id
        LEFT JOIN
            SGDP_UNIDADES ON SGDP_UNIDADES.id = SGDP_MODULACOES.unidade_id
        WHERE
            SGDP_MODULACOES.data_fim IS NULL OR SGDP_MODULACOES.data_fim > NOW();
        """
    
    df = pd.read_sql(query, con=db.engine, dtype="str")

    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_analitico = pd.read_excel(PATH_MODULACOES_ANALITICO, dtype="str")

    # Retornando o DataFrame
    return df_analitico


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_diff(df_banco, df_analitico, ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("banco", "analitico"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos vínculos
    novas_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o vínculo ainda não existe no banco de dados
        if row.source == "analitico":

            # Cria um registro a ser adicionado ao banco de dados
            modulacao = _adicionar_novo_registro(row)

            # Adiciona o registro à lista de vínculos a serem adicionados
            if modulacao:
                novas_registros.append(modulacao)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
            _finalizar_registro(row, diff)  
            
    # Adiciona os novos vínculos ao banco de dados
    db.session.add_all(novas_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Modulacao:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Modulacao: Novo registro adicionado ao banco de dados.
    """

    # Busca o vínculo no banco de dados
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    # Busca a unidade no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl).first()

    # Cria o registro
    modulacao = Modulacao(
        vinculo_id=vinculo.id,
        unidade_id=unidade.id,
        funcao_id=row.funcao_id,
        carga_horaria=row.carga_horaria,
        data_inicio=row.data_inicio,
        data_fim=row.data_fim
    )

    # Retorna o registro
    return modulacao


def _finalizar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Salva um log para verificar um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças.
    """

    # Data para finalizar o registro
    data_fim = datetime.now().date() - timedelta(days=1)

    # Atualiza o dataframe para ser mostrado na tabela de diferenças
    df.loc[row.Index, "data_fim"] = data_fim

    # Busca o registro da modulação
    modulacao = Modulacao.query.get(row.id)

    # Altera a data fim para a data de ontem
    modulacao.data_fim = data_fim


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_modulacoes():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)

    logging.info("Atualização de vínculos finalizada.")
    return {
        "html": diff_to_html(diff, ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("banco", "analitico")),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }