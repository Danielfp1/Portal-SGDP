# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
from sqlalchemy.dialects import mssql

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_FUNCOES
from app.models.base.Funcao import Funcao
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_funcoes_banco():
    """Obtém as funções do banco de dados."""

    # Criando a query para obter as funções do banco de dados
    query = str(
        Funcao.query.with_entities(
        Funcao.id,
        Funcao.descricao,
        Funcao.classificacao,
        Funcao.data_inicio_da_vigencia,
        Funcao.data_fim_da_vigencia)
        .statement.compile(dialect=mssql.dialect(), compile_kwargs={"literal_binds": True}))

    query = "SELECT id, descricao, classificacao, data_inicio_da_vigencia, data_fim_da_vigencia FROM SGDP_FUNCOES;"
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_funcoes_modulacao():
    """Obtém as funções extraídas da modulação."""
    return pd.read_excel(PATH_FUNCOES, dtype="str")


def _atualizar_dados(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se a função já existe no banco de dados, mas sumiu da modulação
        else:
                
            # Verifica o registro
            _verificar_registro(row, diff)
            
    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco, df_modulacao):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_modulacao, "id", ["descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], ("_banco", "_modulacao"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> Funcao:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Funcao: Novo registro adicionado ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Funcao(
        id=row.id,
        descricao=row.descricao_modulacao,
        classificacao=row.classificacao_modulacao,
        data_inicio_da_vigencia=row.data_inicio_da_vigencia_modulacao,
        data_fim_da_vigencia=row.data_fim_da_vigencia_modulacao,
    )


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    funcao = Funcao.query.get(row.id)

    # Atualiza o registro
    funcao.descricao = row.descricao_modulacao
    funcao.classificacao = row.classificacao_modulacao
    funcao.data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao
    funcao.data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao
    

def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "descricao_modulacao"] = row.descricao_banco
    df.loc[row.Index, "classificacao_modulacao"] = row.classificacao_banco
    df.loc[row.Index, "data_inicio_da_vigencia_modulacao"] = row.data_inicio_da_vigencia_banco
    df.loc[row.Index, "data_fim_da_vigencia_modulacao"] = row.data_fim_da_vigencia_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de funções.")
    df_banco = _obter_funcoes_banco()
    df_modulacao = _obter_funcoes_modulacao()

    logging.info("Corrigindo as inconsistências de funções.")
    diff = _calcular_diferencas(df_banco, df_modulacao)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_FUNCOES")
    
    logging.info("Atualização das funções finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_modulacao"), ["id", "descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto para acessar o banco de dados
    app = create_context()
    with app.app_context():

        # Atualiza as funções
        atualizar_funcoes()