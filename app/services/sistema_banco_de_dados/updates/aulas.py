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
from app.models.Aula import Aula
from app.services.sistema_banco_de_dados.page_info.page_info import PATH_AULAS_ANALITICO
from app.utils.pandas_utils import return_diff, diff_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    query = """
        SELECT
            SGDP_AULAS.id,
            SGDP_VINCULOS.vinculo,
            SGDP_AULAS.funcao_id,
            SGDP_UNIDADES.mdl,
            SGDP_AULAS.codigo_composicao,
            SGDP_AULAS.composicao,
            SGDP_AULAS.serie,
            SGDP_AULAS.codigo_turma,
            SGDP_AULAS.turma,
            SGDP_AULAS.turno,
            SGDP_AULAS.integral,
            SGDP_AULAS.semestral,
            SGDP_AULAS.codigo_disciplina,
            SGDP_AULAS.disciplina,
            SGDP_AULAS.base_matriz,
            SGDP_AULAS.codigo_area_do_conhecimento,
            SGDP_AULAS.area_do_conhecimento,
            SGDP_AULAS.tipo_carga_horaria,
            SGDP_AULAS.carga_horaria_matriz,
            SGDP_AULAS.carga_horaria_aulas,
            SGDP_AULAS.carga_horaria_horas,
            SGDP_AULAS.substituicao,
            SGDP_AULAS.fase,
            SGDP_AULAS.relatorio,
            SGDP_AULAS.tipo_relatorio,
            SGDP_AULAS.tipo_relatorio_agrupado,
            SGDP_AULAS.tipo_mediacao_pedagogica,
            SGDP_AULAS.ensino_modalidade,
            SGDP_AULAS.ensino_nivel,
            SGDP_AULAS.data_inicio,
            SGDP_AULAS.data_fim
        FROM
            SGDP_AULAS
        LEFT JOIN
            SGDP_VINCULOS ON SGDP_VINCULOS.id = SGDP_AULAS.vinculo_id
        LEFT JOIN
            SGDP_UNIDADES ON SGDP_UNIDADES.id = SGDP_AULAS.unidade_id
        WHERE
            SGDP_AULAS.data_fim IS NULL OR SGDP_AULAS.data_fim > NOW();
        """
    
    df = pd.read_sql(query, con=db.engine, dtype="str")

    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_analitico = pd.read_csv(PATH_AULAS_ANALITICO, dtype="str")

    # Retornando o DataFrame
    return df_analitico


def _calcular_diferencas(df_banco, df_analitico):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_diff(df_banco, df_analitico, ["vinculo", "funcao_id", "mdl", "codigo_composicao", "composicao", "serie", "codigo_turma", "turma", "turno", "integral", "semestral", "codigo_disciplina", "disciplina", "base_matriz", "codigo_area_do_conhecimento", "area_do_conhecimento", "tipo_carga_horaria", "carga_horaria_matriz", "carga_horaria_aulas", "carga_horaria_horas", "substituicao", "fase", "relatorio", "tipo_relatorio", "tipo_relatorio_agrupado", "tipo_mediacao_pedagogica", "ensino_modalidade", "ensino_nivel", "data_inicio", "data_fim"], ("banco", "analitico"))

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


def _adicionar_novo_registro(row: pd.Series, df: pd.DataFrame) -> Aula:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.
        df (pd.DataFrame): DataFrame com as diferenças.

    Returns:
        Aula: Novo registro adicionado ao banco de dados.
    """

    # Busca as chaves estrangeiras
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl).first()

    # Cria o registro
    aula = Aula(
        vinculo_id=vinculo.id,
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
        tipo_carga_horaria=row.tipo_carga_horaria,
        carga_horaria_matriz=row.carga_horaria_matriz,
        carga_horaria_semanal=row.carga_horaria_semanal,
        substituicao=row.substituicao,
        fase=row.fase,
        relatorio=row.relatorio,
        tipo_relatorio=row.tipo_relatorio,
        tipo_relatorio_agrupado=row.tipo_relatorio_agrupado,
        tipo_mediacao_pedagogica=row.tipo_mediacao_pedagogica,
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

    logging.info("Carregando dados.")
    df_banco = _obter_dados_banco()
    df_analitico = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_analitico)
    _atualizar_dados(diff)

    logging.info("Atualização de vínculos finalizada.")
    return {
        "html": diff_to_html(diff, ["vinculo", "funcao_id", "mdl", "codigo_composicao", "composicao", "serie", "codigo_turma", "turma", "turno", "integral", "semestral", "codigo_disciplina", "disciplina", "base_matriz", "codigo_area_do_conhecimento", "area_do_conhecimento", "tipo_carga_horaria", "carga_horaria_matriz", "carga_horaria_aulas", "carga_horaria_horas", "substituicao", "fase", "relatorio", "tipo_relatorio", "tipo_relatorio_agrupado", "tipo_mediacao_pedagogica", "ensino_modalidade", "ensino_nivel", "data_inicio", "data_fim"], ("banco", "analitico")),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }