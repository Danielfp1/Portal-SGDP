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
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.Servidor import Servidor
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_MODULACOES_SEM_VINCULO_ANALITICO
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    # Query para obter as modulações ativas
    query = """
        SELECT
            SGDP_MODULACOES.id,
            SGDP_SERVIDORES.cpf,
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
        LEFT JOIN
            SGDP_SERVIDORES ON SGDP_SERVIDORES.id = SGDP_VINCULOS.servidor_id
        WHERE
            (SGDP_MODULACOES.data_fim IS NULL OR SGDP_MODULACOES.data_fim >= CURRENT_DATE) AND (SGDP_VINCULOS.vinculo IS NULL);
        """
    df = pd.read_sql(query, con=db.engine, dtype="str")

    # Trata a formatação de alguns dados
    df['funcao_id'] = df['funcao_id'].str.replace(r'(^0+)|(\.0$)', '', regex=True)
    df['carga_horaria'] = df['carga_horaria'].str.replace(r'\.0$', '', regex=True)

    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df = pd.read_excel(PATH_MODULACOES_SEM_VINCULO_ANALITICO, dtype="str")

    # Trata a formatação de alguns dados
    df['funcao_id'] = df['funcao_id'].str.replace(r'(^0+)|(\.0$)', '', regex=True)
    df['carga_horaria'] = df['carga_horaria'].str.replace(r'\.0$', '', regex=True)

    # Retornando o DataFrame
    return df


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Remove registros iguais
    diff = return_diff(df_banco, df_analitico, ["cpf", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("banco", "analitico"))

    # Retorna as diferenças
    diff = diff_to_return_updates(diff, ["cpf", "funcao_id", "mdl"], ("banco", "analitico"), ["_banco", "_analitico"])

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos vínculos
    novas_registros = []

    # Adiciona uma coluna para marcar se o registro foi processado
    diff["processado"] = None

    # Itera sobre as diferenças
    for index, row in diff.iterrows():

        # Verifica se é um novo registro adicionado em _atualizar_registro e já foi processado
        if row["processado"]:
            continue

        # Verifica se o vínculo ainda não existe no banco de dados
        elif row["merge"] == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            modulacao = _adicionar_novo_registro(row)

            # Adiciona o registro à lista de vínculos a serem adicionados
            if modulacao:
                novas_registros.append(modulacao)

        elif row["merge"] == "both":

            # Atualiza o registro
            modulacao = _atualizar_registro(index, row, diff)

            # Adiciona o registro à lista de vínculos a serem adicionados
            if modulacao:
                novas_registros.append(modulacao)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
            _finalizar_registro(index, row, diff)  
            
    # Adiciona os novos vínculos ao banco de dados
    db.session.add_all(novas_registros)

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
    vinculo = Vinculo.query.join(Servidor).filter(Servidor.cpf == row["cpf"]).first()

    # Busca a unidade no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row["mdl"]).first()

    # Cria o registro
    modulacao = Modulacao(
        vinculo_id=vinculo.id,
        unidade_id=unidade.id,
        funcao_id=row["funcao_id"],
        carga_horaria=row["carga_horaria_analitico"],
        data_inicio=row["data_inicio_analitico"],
        data_fim=row["data_fim_analitico"]
    )

    # Retorna o registro
    return modulacao


def _atualizar_registro(index: int, row: pd.Series, df: pd.DataFrame) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        index (int): Índice da linha do DataFrame com os dados a serem atualizados.
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
        df (pd.DataFrame): DataFrame com as diferenças.
    """
    
    # Finaliza o registro antigo
    _finalizar_registro(index, row, df)

    # Atualiza o registro no dataframe de diferenças para mostrar como finalizado na tabela de diferenças
    df.loc[index, "merge"] = "left_only"

    # Cria novo registro para a nova modulação
    new_row = row.copy()

    # Atualiza o novo registro para mostrar como novo na tabela de diferenças
    new_row["merge"] = "right_only"

    # Marca o novo registro como processado para não repetir a operação
    new_row["processado"] = True

    # Atualiza as datas de início e fim para o novo registro
    new_row["data_inicio_analitico"] = datetime.now().date().strftime('%Y-%m-%d')

    # Adiciona o novo registro ao dataframe de diferenças para mostrar como novo na tabela de diferenças
    df.loc[len(df)] = new_row

    # Adiciona um novo registro
    modulacao = _adicionar_novo_registro(new_row)

    # Retorna o novo registro
    return modulacao


def _finalizar_registro(index: int, row: pd.Series, df: pd.DataFrame) -> None:
    """
    Salva um log para verificar um registro no banco de dados.

    Args:
        index (int): Índice da linha do DataFrame com os dados a serem verificados.
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças.
    """

    # Data para finalizar o registro
    data_fim = (datetime.now().date() - timedelta(days=1)).strftime('%Y-%m-%d')

    # Atualiza o dataframe para ser mostrado na tabela de diferenças
    df.loc[index, "data_fim_banco"] = data_fim

    # Busca o registro da modulação
    modulacao = Modulacao.query.get(row["id_banco"])

    # Altera a data fim para a data de ontem
    modulacao.data_fim = data_fim


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_modulacoes_sem_vinculo():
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
        "html": diff_updates_to_html(diff, ["cpf", "funcao_id", "mdl"], ["cpf", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("_banco", "_analitico"), "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }