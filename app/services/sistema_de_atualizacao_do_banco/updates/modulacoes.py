# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import re

# Imports de terceiros
import pandas as pd
import numpy as np
from sqlalchemy import or_

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.Servidor import Servidor
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_MODULACOES_ANALITICO
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    # Query para obter as modulações ativas dos servidores sem vínculo
    query = (Modulacao.query
        .with_entities(
            Modulacao.id,
            Vinculo.vinculo,
            Modulacao.vinculo_id,
            Modulacao.funcao_id,
            Unidade.mdl,
            Modulacao.unidade_id,
            Modulacao.carga_horaria,
            Modulacao.data_inicio,
            Modulacao.data_fim)
        .join(Vinculo, Vinculo.id == Modulacao.vinculo_id)
        .join(Unidade, Unidade.id == Modulacao.unidade_id)
        .filter(Vinculo.vinculo.is_not(None),or_(Modulacao.data_fim.is_(None),Modulacao.data_fim >= datetime.now().date())))
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")

    # Trata a formatação de alguns dados numéricos que estão como string e vieram com zeros à esquerda ou '.0' no final
    # df['carga_horaria'] = df['carga_horaria'].map(lambda x: re.sub(r'(^0+)|(\.0$)', '', x))

    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df = pd.read_excel(PATH_MODULACOES_ANALITICO, dtype="str")

    # Trata a formatação de alguns dados numéricos que estão como string e vieram com zeros à esquerda ou '.0' no final
    # df['carga_horaria'] = df['carga_horaria'].map(lambda x: re.sub(r'(^0+)|(\.0$)', '', x))

    # Retornando o DataFrame
    return df


def _formatar_dados(df):
    """Formata as datas dos DataFrames."""

    # Formata a carga horária
    df["carga_horaria"] = pd.to_numeric(df["carga_horaria"]).map("{:.2f}".format)

    # Retorna o DataFrame
    return df


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Remove registros iguais
    diff = return_diff(df_banco, df_analitico, ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("banco", "analitico"))

    # Retorna as diferenças
    diff = diff_to_return_updates(diff, ["vinculo", "funcao_id", "mdl"], ("banco", "analitico"), ["_banco", "_analitico"])

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Itera sobre as diferenças
    for index, row in diff.iterrows():

        # Verifica se o vínculo ainda não existe no banco de dados
        if row["merge"] == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            _adicionar_novo_registro(row)

        elif row["merge"] == "both":

            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
            _finalizar_registro(row)  

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Modulacao:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.
        df (pd.DataFrame): DataFrame com as diferenças.

    Returns:
        Modulacao: Novo registro adicionado ao banco de dados.
    """

    # Busca o vínculo no banco de dados
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row["vinculo"]).first()

    # Busca a unidade no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row["mdl"]).first()

    # Verifica se essa modulação já existe, mas não foi pega porque já deveria estar inativa
    modulacao =  Modulacao.query.filter(Modulacao.vinculo_id == vinculo.id, Modulacao.unidade_id == unidade.id, Modulacao.funcao_id == row["funcao_id"], Modulacao.data_inicio == row["data_inicio_analitico"]).first()
    if modulacao:

        # Atualiza o registro
        modulacao.carga_horaria = row["carga_horaria_analitico"]
        modulacao.data_fim = row["data_fim_analitico"]

        # Atualiza o registro no dataframe para ser mostrado corretamente na tabela de diferenças
        row["carga_horaria_banco"] = modulacao.carga_horaria
        row["data_inicio_banco"] = modulacao.data_inicio
        row["data_fim_banco"] = modulacao.data_fim
        row["merge"] = "both"

        # Retorna para não criar um novo registro
        return

    # Cria o registro
    modulacao = Modulacao(
        vinculo_id=vinculo.id,
        unidade_id=unidade.id,
        funcao_id=row["funcao_id"],
        carga_horaria=row["carga_horaria_analitico"],
        data_inicio=row["data_inicio_analitico"],
        data_fim=row["data_fim_analitico"]
    )
    db.session.add(modulacao)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """

    # Busca o registro da modulação no banco de dados
    modulacao = Modulacao.query.get(row["id_banco"])

    # Verifica por CH válida
    if not row["carga_horaria_analitico"] or int(float(row["carga_horaria_analitico"])) == 0:

        # Verifica se possui data fim
        if not row["data_fim_analitico"]:
            raise ValueError(f"Modulação com carga horária zerada e sem data fim: ID={modulacao.id}")

        # Finaliza o registro
        modulacao.data_fim = row["data_fim_analitico"]
        return        

    # Atualiza o registro
    modulacao.carga_horaria = row["carga_horaria_analitico"]
    modulacao.data_fim = row["data_fim_analitico"]


def _finalizar_registro(row: pd.Series) -> None:
    """
    Salva um log para verificar um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
    """

    # Busca o registro da modulação no banco de dados
    modulacao = Modulacao.query.get(row["id_banco"])

    # Atualiza a data fim da modulação para ontem
    modulacao.data_fim = (datetime.now().date() - timedelta(days=1)).strftime('%Y-%m-%d')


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

    logging.info("Formatando os dados.")
    df_banco = _formatar_dados(df_banco)
    df_analitico = _formatar_dados(df_analitico)

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_MODULACOES")
    
    logging.info("Atualização de vínculos finalizada.")
    return {
        "html": diff_updates_to_html(diff, ["vinculo", "funcao_id", "mdl"], ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("_banco", "_analitico"), "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }