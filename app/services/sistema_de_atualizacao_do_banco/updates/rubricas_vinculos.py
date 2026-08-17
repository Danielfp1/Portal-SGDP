# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import numpy as np
import pandas as pd

# Imports locais
from app.config.db import db
from app.models.base.Referencia import Referencia
from app.models.base.Vinculo import Vinculo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_RUBRICAS_SERVIDORES
from app.models.base.RubricaVinculo import RubricaVinculo
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


# def _obter_rubricas_banco():
#     """Obtém as rubricas do banco de dados."""

#     # Cria a query
#     query = (RubricaVinculo.query
#         .with_entities(
#             RubricaVinculo.id,
#             Referencia.mes,
#             Referencia.ano,
#             Vinculo.vinculo,
#             RubricaVinculo.rubrica_id,
#             RubricaVinculo.valor)
#         .join(Referencia, Referencia.id == RubricaVinculo.referencia_id)
#         .join(Vinculo, Vinculo.id == RubricaVinculo.vinculo_id)
#         .filter(Referencia.ano == datetime.now().year, Referencia.mes == datetime.now().month, Vinculo.vinculo.is_not(None)))
    
#     # Executa a query
#     df = pd.read_sql(query.statement, db.engine, dtype="str")

#     # Retorna o DataFrame
#     return df

def _obter_rubricas_banco():
    """Obtém as rubricas do banco de dados apenas para a referência atual."""
    hoje = datetime.now()
    query = (RubricaVinculo.query
             .with_entities(
                 RubricaVinculo.id, 
                 Referencia.mes, 
                 Referencia.ano, 
                 Vinculo.vinculo, 
                 RubricaVinculo.rubrica_id, 
                 RubricaVinculo.valor)
             .join(Referencia, Referencia.id == RubricaVinculo.referencia_id)
             .join(Vinculo, Vinculo.id == RubricaVinculo.vinculo_id)
             .filter(
                 Referencia.ano == str(hoje.year), 
                 Referencia.mes == str(hoje.month).zfill(2), 
                 Vinculo.vinculo.is_not(None)
             ))
    return pd.read_sql(query.statement, db.engine, dtype="str")

def _obter_dados_datasource():
    """Obtém as rubricas extraídas do RHNet."""

    # Lê o arquivo de rubricas
    df = pd.read_excel(PATH_RUBRICAS_SERVIDORES, dtype="str")

    # Retorna o DataFrame
    return df


def _formatar_dados(df: pd.DataFrame, source: str):
    """Formata as datas dos DataFrames."""

    # Verifica a fonte dos dados
    if source == "banco":
        
        # Formata o valor da rubrica: 1000.00 -> 1000.00
        df["valor"] = pd.to_numeric(df["valor"]).map("{:.2f}".format)

        # Formata o valor do mês: 1 -> 01
        df["mes"] = df["mes"].map("{:0>2}".format)

    elif source == "folha":

        # Formata o valor da rubrica: 1.000,00 -> 1000.00
        df["valor"] = df["valor"].str.replace(".", "")
        df["valor"] = df["valor"].str.replace(",", ".")
        df["valor"] = pd.to_numeric(df["valor"]).map("{:.2f}".format)

    # Retorna o DataFrame
    return df


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza as rubricas no banco de dados.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Cria uma lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            rubrica = _adicionar_novo_registro(row)

            # Adiciona o novo registro ao banco de dados
            if rubrica:
                novos_registros.append(rubrica)

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se o cargo já existe no banco de dados, mas sumiu da folha de pagamento
        else:

            # Remove o registro do banco de dados
            _remover_registro(row, diff)

    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


# def _calcular_diferencas(df_banco, df_folha):
#     """Calcula as diferenças entre os DataFrames."""

#     # Verifica se há registros para comparar
#     if df_folha.empty:
#         return pd.DataFrame()
    
#     # Verifica se a referência da folha está atualizada
#     referencia = datetime.now()
#     if df_folha["mes"][0] != str(referencia.month).zfill(2) or df_folha["ano"][0] != str(referencia.year).zfill(4):
#         return pd.DataFrame()

#     # Remove registros iguais
#     diff = return_diff(df_banco, df_folha, ["mes", "ano", "vinculo", "rubrica_id", "valor"], ["banco", "folha"])

#     # Retorna as diferenças
#     diff = diff_to_return_updates(diff, ["mes", "ano", "vinculo", "rubrica_id"], ("banco", "folha"), ("_banco", "_folha"))

#     # Substitui os valores nulos por None
#     diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

#     # Renomeia a coluna _merge para merge
#     diff = diff.rename(columns={"_merge": "merge"})

#     # Retorna as diferenças
#     return diff

def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças garantindo que o Excel seja filtrado pela data atual."""
    if df_folha.empty:
        return pd.DataFrame()

    hoje = datetime.now()
    mes_atual = str(hoje.month).zfill(2)
    ano_atual = str(hoje.year)

    # CORREÇÃO CRÍTICA: Filtra o Excel para processar APENAS o mês/ano atual
    # Isso impede que registros de 2025 no arquivo sejam tratados como "novos" em 2026
    df_folha = df_folha[(df_folha["mes"] == mes_atual) & (df_folha["ano"] == ano_atual)].copy()
    
    if df_folha.empty:
        logging.warning(f"Nenhum dado encontrado no Excel para a referência {mes_atual}/{ano_atual}")
        return pd.DataFrame()

    # Comparação exata entre Banco (Mês Atual) e Folha (Mês Atual)
    diff = return_diff(df_banco, df_folha, ["mes", "ano", "vinculo", "rubrica_id", "valor"], ["banco", "folha"])
    diff = diff_to_return_updates(diff, ["mes", "ano", "vinculo", "rubrica_id"], ("banco", "folha"), ("_banco", "_folha"))
    
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})
    return diff.rename(columns={"_merge": "merge"})

def _adicionar_novo_registro(row: pd.Series) -> RubricaVinculo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        RubricaVinculo: Novo registro adicionado ao banco de dados.
    """

    # Busca as chaves estrangeiras
    referencia = Referencia.query.filter(Referencia.mes == row.mes, Referencia.ano == row.ano).first()
    if not referencia:
        referencia = Referencia(mes=row.mes, ano=row.ano)
        referencia.save()
            
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
    if not vinculo:
        raise ValueError(f"Vínculo {row.vinculo} não encontrado no banco de dados.")

    # Cria e retorna o novo registro
    return RubricaVinculo(
        referencia_id=referencia.id,
        vinculo_id=vinculo.id,
        rubrica_id=row.rubrica_id,
        valor=row.valor_folha)


# def _atualizar_registro(row: pd.Series) -> None:
#     """
#     Atualiza um registro no banco de dados.

#     Args:
#         row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
#     """
    
#     # Procura o registro no banco de dados
#     rubrica_vinculo = RubricaVinculo.query.get(row.id_banco)

#     # Atualiza o registro
#     rubrica_vinculo.referencia_id = Referencia.query.filter(Referencia.mes == row.mes and Referencia.ano == row.ano).first().id
#     rubrica_vinculo.vinculo_id = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first().id
#     rubrica_vinculo.rubrica_id = row.rubrica_id
#     rubrica_vinculo.valor = row.valor_folha

def _atualizar_registro(row: pd.Series) -> None:
    """Atualiza um registro usando a sintaxe correta de filtro do SQLAlchemy."""
    rubrica_vinculo = RubricaVinculo.query.get(row.id_banco)
    
    # CORREÇÃO: Use vírgula para múltiplos filtros (implica AND) ou a função and_
    ref = Referencia.query.filter(
        Referencia.mes == row.mes, 
        Referencia.ano == row.ano
    ).first()
    
    if ref:
        rubrica_vinculo.referencia_id = ref.id
        rubrica_vinculo.valor = row.valor_folha
        # vinculo_id e rubrica_id geralmente não mudam em um update, 
        # mas se precisar, mantenha as linhas abaixo:
        # rubrica_vinculo.rubrica_id = row.rubrica_id

def _remover_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Remove o registro do banco de dados e adiciona na tabela de diferenças.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "valor_folha"] = row.valor_banco

    # Remove o registro do banco
    rurbica_vinculo = RubricaVinculo.query.get(row.id_banco)
    db.session.delete(rurbica_vinculo)


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_rubricas_vinculos():
    """
    Função para obter as rubricas do banco de dados e do RHNet, calcular as diferenças e atualizar as rubricas no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de rubricas.")
    df_banco = _obter_rubricas_banco()
    df_folha = _obter_dados_datasource()

    logging.info("Formatando os dados.")
    df_banco = _formatar_dados(df_banco, "banco")
    df_folha = _formatar_dados(df_folha, "folha")

    logging.info("Corrigindo as inconsistências de rubricas.")
    diff = _calcular_diferencas(df_banco, df_folha)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_RUBRICAS_VINCULOS")

    logging.info("Atualização das rubricas finalizada.")
    return {
        "html": diff_updates_to_html(diff, ["mes", "ano", "vinculo", "rubrica_id"], ["mes", "ano", "vinculo", "rubrica_id", "valor"], ("_banco", "_folha"), "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }