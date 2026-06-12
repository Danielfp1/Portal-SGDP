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
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_FUNCOES, PATH_FUNCOES_HISTORICO
from app.models.base.Funcao import Funcao
from app.models.base.FuncaoHistorico import FuncaoHistorico
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco(model):
    """Obtém as funções do banco de dados."""
    # Criando a query para obter as funções do banco de dados
    query = str(model.query.statement)
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_dados_modulacao(path):
    """Obtém as funções extraídas da modulação."""
    return pd.read_excel(path, dtype="str")


def _atualizar_dados(diff, model):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row, model))

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row, model)

        # Verifica se a função já existe no banco de dados, mas sumiu da modulação
        else:
                
            # Verifica o registro
            _verificar_registro(row, diff, model)
            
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

def _calcular_diferencas_historico(df_historico_banco, df_historico_modulacao):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(
        df1=df_historico_banco,
        df2=df_historico_modulacao.rename(columns={"id": "funcao_id"}),
        on=["funcao_id", "data_inicio_da_vigencia"],
        colunas=["descricao", "classificacao", "data_fim_da_vigencia"],
        suffixes=("_banco", "_modulacao")
    )

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff

def _adicionar_novo_registro(row: pd.Series, model) -> Funcao:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Funcao: Novo registro adicionado ao banco de dados.
    """

    # Verifica qual model está sendo passado na função
    if model.__name__ == 'Funcao':
        return Funcao(
            id = row.id,
            descricao = row.descricao_modulacao,
            classificacao = row.classificacao_modulacao,
            data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao,
            data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao
        )
    elif model.__name__ == 'FuncaoHistorico':
        return FuncaoHistorico(
            funcao_id = row.funcao_id,
            descricao = row.descricao_modulacao,
            classificacao = row.classificacao_modulacao,
            data_inicio_da_vigencia = row.data_inicio_da_vigencia,
            data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao
        )
    else:
        raise ValueError(f"Model {model.__name__} não suportado em _adicionar_novo_registro.")

def _atualizar_registro(row: pd.Series, model) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    registro = model.query.get(row.id)

    # Atualiza o registro
    registro.descricao = row.descricao_modulacao
    registro.classificacao = row.classificacao_modulacao
    registro.data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao

    # Atualiza a data_inicio_da_vigencia apenas na tabela Funcao
    if model.__name__ == 'Funcao':
        registro.data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao
    

def _verificar_registro(row: pd.Series, df: pd.DataFrame, model) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "descricao_modulacao"] = row.descricao_banco
    df.loc[row.Index, "classificacao_modulacao"] = row.classificacao_banco
    df.loc[row.Index, "data_fim_da_vigencia_modulacao"] = row.data_fim_da_vigencia_banco

    if model.__name__ == 'Funcao':
        df.loc[row.Index, "data_inicio_da_vigencia_modulacao"] = row.data_inicio_da_vigencia_banco
    elif model.__name__ == 'FuncaoHistorico':
        df.loc[row.Index, "data_inicio_da_vigencia_modulacao"] = row.data_inicio_da_vigencia


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    # Compara os dados das funções do banco e do arquivo excel da modulação
    logging.info("Carregando dados de funções.")
    df_banco = _obter_dados_banco(Funcao)
    df_modulacao = _obter_dados_modulacao(PATH_FUNCOES)
    logging.info("Corrigindo as inconsistências de funções.")
    diff = _calcular_diferencas(df_banco, df_modulacao)

    _atualizar_dados(diff, Funcao)
    set_ultima_atualizacao("SGDP_FUNCOES")

    # Compara os dados das funções históricas do banco e do arquivo excel da modulação
    logging.info("Carregando dados de funções históricas.")
    df_historico_banco = _obter_dados_banco(FuncaoHistorico)
    df_historico_modulacao = _obter_dados_modulacao(PATH_FUNCOES_HISTORICO).dropna(subset=['data_fim_da_vigencia']) # Remove as funções sem data_fim_da_vigencia
    logging.info("Corrigindo as inconsistências de funções históricas.")
    diff_historico = _calcular_diferencas_historico(df_historico_banco, df_historico_modulacao)

    _atualizar_dados(diff_historico, FuncaoHistorico)
    set_ultima_atualizacao("SGDP_FUNCOES_HISTORICO")
    
    logging.info("Atualização das funções finalizada.")
    return {
        "html": update_to_html(diff, "id", ("_banco", "_modulacao"), ["id", "descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }