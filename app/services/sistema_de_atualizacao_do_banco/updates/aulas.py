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
from app.models.base.Aula import Aula
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_AULAS_ANALITICO
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""
    
    # Cria a query
    query = (Aula.query
        .with_entities(
            Aula.id,
            Vinculo.vinculo,
            Aula.funcao_id,
            Unidade.mdl,
            Aula.codigo_composicao,
            Aula.composicao,
            Aula.serie,
            Aula.codigo_turma,
            Aula.turma,
            Aula.turno,
            Aula.integral,
            Aula.semestral,
            Aula.codigo_disciplina,
            Aula.disciplina,
            Aula.base_matriz,
            Aula.codigo_area_do_conhecimento,
            Aula.area_do_conhecimento,
            Aula.carga_horaria_matriz,
            Aula.carga_horaria_aulas,
            Aula.carga_horaria_horas,
            Aula.substituicao,
            Aula.fase,
            Aula.ensino_modalidade,
            Aula.ensino_nivel,
            Aula.data_inicio,
            Aula.data_fim)
        .outerjoin(Vinculo, Vinculo.id == Aula.vinculo_id)
        .outerjoin(Unidade, Unidade.id == Aula.unidade_id)
        .filter(or_(Aula.data_fim.is_(None), Aula.data_fim >= datetime.now().date())))
    
    # Executa a query
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")

    # Trata a formatação de alguns dados numéricos que estão como string e vieram com zeros à esquerda ou '.0' no final
    # df = df.map(lambda x: x if not isinstance(x, str) else re.sub(r'(^0+)|(\.0$)', '', x))
    
    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df = pd.read_excel(PATH_AULAS_ANALITICO, dtype="str")

    # Trata a formatação de alguns dados numéricos que estão como string e vieram com zeros à esquerda ou '.0' no final
    # df = df.map(lambda x: x if not isinstance(x, str) else re.sub(r'(^0+)|(\.0$)', '', x))

    # Retornando o DataFrame
    return df


def _formatar_dados(df):
    """Formata as datas dos DataFrames."""

    # Formata a carga horária
    df["carga_horaria_matriz"] = pd.to_numeric(df["carga_horaria_matriz"]).map("{:.0f}".format)
    df["carga_horaria_aulas"] = pd.to_numeric(df["carga_horaria_aulas"]).map("{:.0f}".format)
    df["carga_horaria_horas"] = pd.to_numeric(df["carga_horaria_horas"]).map("{:.2f}".format)

    # Retorna o DataFrame
    return df


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_diff(df_banco, df_analitico, ["vinculo", "funcao_id", "mdl", "codigo_composicao", "composicao", "serie", "codigo_turma", "turma", "turno", "integral", "semestral", "codigo_disciplina", "disciplina", "base_matriz", "codigo_area_do_conhecimento", "area_do_conhecimento", "carga_horaria_matriz", "carga_horaria_aulas", "carga_horaria_horas", "substituicao", "fase", "ensino_modalidade", "ensino_nivel", "data_inicio", "data_fim"], ("banco", "analitico"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novas_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o vínculo ainda não existe no banco de dados
        if row.source == "analitico":

            # Cria um registro a ser adicionado ao banco de dados
            aula = _adicionar_novo_registro(row)

            # Adiciona o registro à lista de vínculos a serem adicionados
            if aula:
                novas_registros.append(aula)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
            _finalizar_registro(row, diff)  
            
    # Adiciona os novos vínculos ao banco de dados
    db.session.add_all(novas_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Aula:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Aula: Novo registro adicionado ao banco de dados.
    """

    # Busca as chaves estrangeiras
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl).first()

    # Cria o registro
    aula = Aula(
        vinculo_id=vinculo.id,
        funcao_id=row.funcao_id,
        unidade_id=unidade.id,
        codigo_composicao=row.codigo_composicao,
        composicao=row.composicao,
        serie=row.serie,
        codigo_turma=row.codigo_turma,
        turma=row.turma,
        turno=row.turno,
        integral=row.integral,
        semestral=row.semestral,
        codigo_disciplina=row.codigo_disciplina,
        disciplina=row.disciplina,
        base_matriz=row.base_matriz,
        codigo_area_do_conhecimento=row.codigo_area_do_conhecimento,
        area_do_conhecimento=row.area_do_conhecimento,
        carga_horaria_matriz=row.carga_horaria_matriz,
        carga_horaria_horas=row.carga_horaria_horas,
        carga_horaria_aulas=row.carga_horaria_aulas,
        substituicao=row.substituicao,
        fase=row.fase,
        ensino_modalidade=row.ensino_modalidade,
        ensino_nivel=row.ensino_nivel,
        data_inicio=row.data_inicio,
        data_fim=row.data_fim
    )

    # Retorna o registro
    return aula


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
    aula = Aula.query.get(row.id)

    # Altera a data fim para a data de ontem
    aula.data_fim = data_fim


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_aulas():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de aulas.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Formatando os dados.")
    df_banco = _formatar_dados(df_banco)
    df_analitico = _formatar_dados(df_analitico)

    logging.info("Corrigindo as inconsistências de aulas.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_AULAS")

    logging.info("Atualização de aulas finalizada.")
    return {
        "html": diff_to_html(diff, ["vinculo", "funcao_id", "mdl", "codigo_composicao", "composicao", "serie", "codigo_turma", "turma", "turno", "integral", "semestral", "codigo_disciplina", "disciplina", "base_matriz", "codigo_area_do_conhecimento", "area_do_conhecimento", "carga_horaria_matriz", "carga_horaria_aulas", "carga_horaria_horas", "substituicao", "fase", "ensino_modalidade", "ensino_nivel", "data_inicio", "data_fim"], ("banco", "analitico")),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }