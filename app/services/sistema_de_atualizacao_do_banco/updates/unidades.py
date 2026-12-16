# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.config.db import db
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Municipio import Municipio
from app.models.base.Unidade import Unidade
from app.models.base.UnidadeHistorico import UnidadeHistorico
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_UNIDADES, PATH_UNIDADES_ANALITICO, PATH_ESCOLA_ESTRUTURA
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    # Cria a query
    query = str(Unidade.query
        .with_entities(
            CoordenacaoRegional.nome.label("coordenacao_regional"),
            Municipio.nome.label("municipio"),
            Unidade.mdl,
            Unidade.inep,
            Unidade.nome_folha,
            Unidade.nome_analitico,
            Unidade.caracteristica,
            Unidade.tipo,
            Unidade.unidade_superior)
        .outerjoin(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)
        .outerjoin(Municipio, Unidade.municipio_id == Municipio.id)
        .statement)
    
    # Realiza a consulta
    df = pd.read_sql(query, con=db.engine, dtype="str")

    # Retorna o DataFrame
    return df

MAPA_CRE = {
    "CRE-ÁGUAS LINDAS": "CRE-ÁGUAS LINDAS DE GOIÁS",
    "CRE-PALMEIRAS": "CRE-PALMEIRAS DE GOIÁS",
    "CRE-PLANALTINA": "CRE-PLANALTINA DE GOIÁS",
    "CRE-SANTA HELENA": "CRE-SANTA HELENA DE GOIÁS",
}

def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_rhnet = pd.read_excel(PATH_UNIDADES, dtype="str")
    df_analitico = pd.read_excel(PATH_UNIDADES_ANALITICO, dtype="str")
    df_escola_estrutura = pd.read_excel(PATH_ESCOLA_ESTRUTURA, dtype="str")

    df_analitico["coordenacao_regional"] = df_analitico["coordenacao_regional"].replace(MAPA_CRE)

    # Busca o nome da unidade e a unidade superior do RHNet
    df_analitico = df_analitico.merge(df_rhnet[["mdl", "nome_folha", "unidade_superior"]], how="left", on="mdl")

    # Busca o tipo da unidade do Goiás 360
    df_analitico = df_analitico.merge(df_escola_estrutura.rename(columns={"Código Escola": "inep", "Tipo de Atendimento": "tipo"})[["inep", "tipo"]], how="left", on="inep")

    # Retorna o DataFrame
    return df_analitico


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove as casas decimais de colunas numéricas inteiras tratadas como string
    df["inep"] = df["inep"].str.split('.').str[0]
    df["mdl"] = df["mdl"].str.split('.').str[0]
    df["unidade_superior"] = df["unidade_superior"].str.split('.').str[0]

    # Retorna o DataFrame
    return df


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_analitico, "mdl", ["coordenacao_regional", "municipio", "inep", "nome_folha", "nome_analitico", "caracteristica", "tipo", "unidade_superior"], ["_banco", "_analitico"])

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o registro ainda não existe no banco de dados
        if row.merge == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            _adicionar_novo_registro(row)

        # Verifica se a unidade já existe no banco de dados, mas foi modificada
        elif row.merge == "both":

            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se a unidade está ativa no banco de dados, mas não apareceu no analítico
        else:

            # Salva um log para verificar o registro posteriormente
            _verificar_registro(row, diff)  

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> None:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.
    """

    # Busca os ids das chaves estrangeiras
    coordenacao_regional_id = CoordenacaoRegional.query.filter(CoordenacaoRegional.nome == row.coordenacao_regional_analitico).first().id
    municipio_id = Municipio.query.filter(Municipio.nome == row.municipio_analitico).first().id

    # Cria o registro
    unidade = Unidade(
        coordenacao_regional_id=coordenacao_regional_id,
        municipio_id=municipio_id,
        mdl=row.mdl,
        inep=row.inep_analitico,
        nome_folha=row.nome_folha_analitico,
        nome_analitico=row.nome_analitico_analitico,
        caracteristica=row.caracteristica_analitico,
        tipo=row.tipo_analitico,
        unidade_superior=row.unidade_superior_analitico)
    db.session.add(unidade)

    # Cria o registro no histórico
    historico = UnidadeHistorico(
        unidade=unidade,
        coordenacao_regional_id=coordenacao_regional_id,
        municipio_id=municipio_id,
        mdl=row.mdl,
        inep=row.inep_analitico,
        nome_folha=row.nome_folha_analitico,
        nome_analitico=row.nome_analitico_analitico,
        caracteristica=row.caracteristica_analitico,
        tipo=row.tipo_analitico,
        unidade_superior=row.unidade_superior_analitico)
    db.session.add(historico)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o vínculo no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl).first()

    # Atualiza os dados
    unidade.coordenacao_regional_id = CoordenacaoRegional.query.filter(CoordenacaoRegional.nome == row.coordenacao_regional_analitico).first().id
    unidade.municipio_id = Municipio.query.filter(Municipio.nome == row.municipio_analitico).first().id
    unidade.inep = row.inep_analitico
    unidade.nome_folha = row.nome_folha_analitico
    unidade.nome_analitico = row.nome_analitico_analitico
    unidade.caracteristica = row.caracteristica_analitico
    unidade.tipo = row.tipo_analitico
    unidade.unidade_superior = row.unidade_superior_analitico

    # Cria um novo registro no histórico
    historico = UnidadeHistorico(
        unidade=unidade,
        coordenacao_regional_id=unidade.coordenacao_regional_id,
        municipio_id=unidade.municipio_id,
        mdl=unidade.mdl,
        inep=unidade.inep,
        nome_folha=unidade.nome_folha,
        nome_analitico=unidade.nome_analitico,
        caracteristica=unidade.caracteristica,
        tipo=unidade.tipo,
        unidade_superior=unidade.unidade_superior
    )
    db.session.add(historico)


def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    df.loc[row.Index, "coordenacao_regional_analitico"] = row.coordenacao_regional_banco
    df.loc[row.Index, "municipio_analitico"] = row.municipio_banco
    df.loc[row.Index, "inep_analitico"] = row.inep_banco
    df.loc[row.Index, "nome_folha_analitico"] = row.nome_folha_banco
    df.loc[row.Index, "nome_analitico_analitico"] = row.nome_analitico_banco
    df.loc[row.Index, "caracteristica_analitico"] = row.caracteristica_banco
    df.loc[row.Index, "tipo_analitico"] = row.tipo_banco
    df.loc[row.Index, "unidade_superior_analitico"] = row.unidade_superior_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_unidades():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de unidades.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Formatando dados.")
    df_banco = _formatar_dados(df_banco)
    df_analitico = _formatar_dados(df_analitico)

    logging.info("Corrigindo as inconsistências de unidades.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_UNIDADES")

    logging.info("Atualização de unidades finalizada.")
    return {
        "html": update_to_html(diff, "mdl", ("_banco", "_analitico"), ["coordenacao_regional", "municipio", "inep", "nome_folha", "nome_analitico", "caracteristica", "tipo", "unidade_superior"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }