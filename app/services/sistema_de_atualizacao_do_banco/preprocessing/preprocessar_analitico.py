# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime
import re

# Imports de terceiros
import pandas as pd

# Imports locais
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    PATH_ANALITICO,
    PATH_MODULACOES_SEM_VINCULO_ANALITICO,
    PATH_SERVIDORES_ANALITICO, 
    PATH_MODULACOES_ANALITICO, 
    PATH_AULAS_ANALITICO, 
    PATH_VINCULOS_ANALITICO,
    PATH_SEM_VINCULOS_ANALITICO, 
    PATH_COORDENACOES_REGIONAIS_ANALITICO,
    PATH_MUNICIPIOS_ANALITICO,
    PATH_UNIDADES_ANALITICO
)

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _renomear_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Renomeia as colunas do DataFrame.

    Args:
        df (pd.DataFrame): DataFrame a ser renomeado.

    Returns:
        pd.DataFrame: DataFrame renomeado.
    """

    logging.info("Renomeando colunas.")
    return df.rename(columns={
        "COORD. REGIONAL": "coordenacao_regional",
        "MUNICÍPIO": "municipio",
        "CÓDIGO SEGPLAN": "mdl",
        "CÓDIGO MEC": "inep",
        "LOTAÇÃO": "lotacao",
        "CARACTERÍSTICA": "caracteristica",
        "CÓDIGO COMPOSIÇÃO": "codigo_composicao",
        "COMPOSIÇÃO": "composicao",
        "SÉRIE": "serie",
        "TURMA": "turma",
        "CÓDIGO TURMA": "codigo_turma",
        "INTEGRAL": "integral",
        "SEMESTRAL": "semestral",
        "TURNO": "turno",
        "CÓDIGO DISCIPLINA": "codigo_disciplina",
        "DISCIPLINA": "disciplina",
        "BASE MATRIZ": "base_matriz",
        "CÓDIGO ÁREA DE CONHECIMENTO": "codigo_area_do_conhecimento",
        "ÁREA DE CONHECIMENTO": "area_do_conhecimento",
        "CH Matriz": "carga_horaria_matriz",
        "TIPO CH": "tipo_carga_horaria",
        "CH Semanal": "carga_horaria_semanal",
        "CH SERVIDOR": "carga_horaria",
        "CPF SERVIDOR": "cpf",
        "NOME SERVIDOR": "nome",
        "VÍNCULO": "vinculo",
        "SITUAÇÃO DO VÍNCULO": "situacao_vinculo",
        "CÓDIGO DA FUNÇÃO": "funcao_id",
        "FUNÇÃO": "funcao",
        "TIPO DE FUNÇÃO": "tipo_funcao",
        "CÓDIGO CARGO": "cargo_id",
        "NOME CARGO": "cargo",
        "DATA INÍCIO CARGO": "data_inicio_cargo",
        "DATA INÍCIO": "data_inicio_funcao",
        "DATA TERMINO": "data_termino_funcao",
        "SUBSTITUIÇÃO": "substituicao",
        "FASE": "fase",
        "RELATÓRIO": "relatorio",
        "TIPO RELATÓRIO": "tipo_relatorio",
        "TIPO RELATÓRIO AGRUPADO": "tipo_relatorio_agrupado",
        "TIPO DE MEDIAÇÃO PEDAGÓGICA": "tipo_mediacao_pedagogica",
        "ENSINO MODALIDADE": "ensino_modalidade",
        "ENSINO NIVEL": "ensino_nivel",
        "SITUAÇÃO MODULAÇÃO": "situacao_modulacao"
    })


def _extraindo_relatorios(df: pd.DataFrame) -> tuple:
    """
    Extrai relatórios do DataFrame.

    Args:
        df (pd.DataFrame): DataFrame a ser processado.

    Returns:
        tuple: Tupla contendo os DataFrames de modulações, unidades, coordenações regionais, municípios, vínculos, servidores e aulas.
    """

    # Substitui valores nulos por None
    df = df.replace({pd.NA: None, '': None, "-": None})

    # Remove zeros à esquerda das funções
    df['funcao_id'] = df['funcao_id'].map(lambda x: re.sub(r'(^0+)', '', x) if x else None)

    # Converte datas para o formato correto
    df['data_inicio_cargo'] = df['data_inicio_cargo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_inicio_funcao'] = df['data_inicio_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_termino_funcao'] = df['data_termino_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)

    # Filtra apenas modulações aprovadas pela centralizada
    df = df[df["situacao_modulacao"] == "Modulado Centralizada"]

    # Remove as modulações sem CPF
    df = df[~df['cpf'].isna()]

    # Remove as gratificações
    df = df[~df['relatorio'].str.contains('GRATIFICAÇÃO', na=False)]

    # Padronizando nomes de coordenacoes regionais e municípios
    df['coordenacao_regional'] = df['coordenacao_regional'].str.upper()
    df['coordenacao_regional'] = df['coordenacao_regional'].replace({'CENTRO DE ATEND. ED. FLORECER': 'CENTRO DE ATEND. ED. FLORESCER'})
    df['municipio'] = df['municipio'].str.upper().str.strip()

    # Converte a carga horária de aula para hora-relógio para as modulações e hora-aula para as aulas
    df['carga_horaria'] = df['carga_horaria'].replace({None: 0})
    df['carga_horaria'] = df['carga_horaria'].astype('float')
    df.loc[df['tipo_carga_horaria'] == 'Aula', 'carga_horaria'] = df[df['tipo_carga_horaria'] == 'Aula']['carga_horaria'] / 0.75
    df['carga_horaria_aulas'] = df['carga_horaria'] / 1.333333
    df = df.drop(columns=['tipo_carga_horaria'])

    logging.info("Extraindo aulas.")
    aulas = df[~df['disciplina'].isna()]
    aulas = aulas[[
        'vinculo', 'funcao_id', 'mdl', 'codigo_composicao', 'composicao', 'serie', 'codigo_turma', 'turma', 'turno', 'integral', 'semestral', 
        'codigo_disciplina', 'disciplina', 'base_matriz', 'codigo_area_do_conhecimento', 'area_do_conhecimento', 
        'carga_horaria_matriz', 'carga_horaria', 'carga_horaria_aulas', 'substituicao', 'fase', 
        'ensino_modalidade', 'ensino_nivel', 'data_inicio_funcao', 'data_termino_funcao'
    ]]
    aulas = aulas.rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_fim', 'carga_horaria': 'carga_horaria_horas'})

    logging.info("Extraindo unidades.")
    unidades = df[['coordenacao_regional', 'municipio', 'mdl', 'inep', 'lotacao', 'caracteristica']].drop_duplicates()
    unidades = unidades.rename(columns={'lotacao': 'nome_analitico'})

    logging.info("Extraindo coordenações regionais.")
    coordenacoes = unidades[['coordenacao_regional']].drop_duplicates()
    coordenacoes = coordenacoes.rename(columns={'coordenacao_regional': 'nome'})

    logging.info("Extraindo municípios.")
    municipios = unidades[['municipio', 'coordenacao_regional']]
    municipios = municipios.rename(columns={'municipio': 'nome'})
    municipios = municipios.drop_duplicates(subset=['nome'], keep='first')
    municipios.loc[municipios['nome'] == 'GOIÂNIA', 'coordenacao_regional'] = "CRE-GOIÂNIA" # Corrige o caso de Goiânia que pode aparecer CENTRALIZADA ou FLORESCER

    logging.info("Extraindo vínculos.")
    vinculos = df[['vinculo', 'cpf', 'situacao_vinculo', 'cargo_id', 'data_inicio_cargo', 'data_inicio_funcao', 'data_termino_funcao']].drop_duplicates()
    sem_vinculos = vinculos[vinculos['situacao_vinculo'] == 'SEM VÍNCULO SEGPLAN'].drop(columns=['data_inicio_cargo']).rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_fim'}) # Separa servidores sem vínculo com a seduc
    vinculos = vinculos[vinculos['situacao_vinculo'] != 'SEM VÍNCULO SEGPLAN'].drop(columns=['data_inicio_funcao', 'data_termino_funcao']).rename(columns={'data_inicio_cargo': 'data_inicio'})                 # Separa servidores com vínculo com a seduc
    sem_vinculos['source'] = 'analitico'                                                                                                                                                                        # Adiciona a fonte dos dados para posterior comparação
    vinculos['source'] = 'analitico'                                                                                                                                                                            # Adiciona a fonte dos dados para posterior comparação

    logging.info("Extraindo servidores.")
    servidores = df[['cpf', 'nome']].drop_duplicates()

    logging.info("Extraindo modulações.")

    # Separa modulações com e sem vínculo
    modulacoes = df[['vinculo', 'cpf', 'situacao_vinculo', 'funcao_id', 'mdl', 'carga_horaria', 'data_inicio_funcao', 'data_termino_funcao']].copy()
    modulacoes_sem_vinculo = modulacoes[modulacoes['situacao_vinculo'] == 'SEM VÍNCULO SEGPLAN']
    modulacoes = modulacoes[modulacoes['situacao_vinculo'] != 'SEM VÍNCULO SEGPLAN']
    
    # Remove colunas desnecessárias e renomeia colunas
    modulacoes_sem_vinculo = modulacoes_sem_vinculo.drop(columns=['vinculo', 'situacao_vinculo']).rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_fim'})
    modulacoes = modulacoes.drop(columns=['cpf', 'situacao_vinculo']).rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_fim'})
    
    # Agrupa as modulações de acordo com a função, mdl e carga horária
    modulacoes_sem_vinculo = modulacoes_sem_vinculo.groupby(['cpf', 'funcao_id', 'mdl']).agg({'carga_horaria': 'sum', 'data_inicio': 'min', 'data_fim': 'max'}).reset_index()
    modulacoes["data_fim"] = pd.to_datetime(modulacoes["data_fim"])
    modulacoes = modulacoes.groupby(['vinculo', 'funcao_id', 'mdl']).agg({'carga_horaria': 'sum', 'data_inicio': 'min', 'data_fim': 'max'}).reset_index()

    # Retorna os DataFrames
    return modulacoes, modulacoes_sem_vinculo, unidades, coordenacoes, municipios, servidores, aulas, vinculos, sem_vinculos

# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================

def preprocessar_analitico() -> dict:
    """
    Função que aplica o serviço de pré-processamento no analítico.

    Returns:
        dict: Dicionário com a mensagem de conclusão do pré-processamento e a data da última atualização.
    """

    logging.info("Carregando dados do analítico.")
    df = pd.read_excel(PATH_ANALITICO, dtype="str")

    logging.info("Renomeando colunas do analítico.")
    df = _renomear_colunas(df)

    logging.info("Extraindo relatórios do analítico.")
    modulacoes, modulacoes_sem_vinculo, unidades, coordenacoes, municipios, servidores, aulas, vinculos, sem_vinculos = _extraindo_relatorios(df)

    logging.info("Salvando relatórios extraídos do analítico.")
    modulacoes.to_excel(PATH_MODULACOES_ANALITICO, index=False)
    modulacoes.to_excel(rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Frequência\Analítico\resumo_{datetime.now().strftime('%d-%m-%Y')}.xlsx", index=False)
    modulacoes_sem_vinculo.to_excel(PATH_MODULACOES_SEM_VINCULO_ANALITICO, index=False)
    unidades.to_excel(PATH_UNIDADES_ANALITICO, index=False)
    coordenacoes.to_excel(PATH_COORDENACOES_REGIONAIS_ANALITICO, index=False)
    municipios.to_excel(PATH_MUNICIPIOS_ANALITICO, index=False)
    vinculos.to_excel(PATH_VINCULOS_ANALITICO, index=False)
    servidores.to_excel(PATH_SERVIDORES_ANALITICO, index=False)
    sem_vinculos.to_excel(PATH_SEM_VINCULOS_ANALITICO, index=False)
    aulas.to_excel(PATH_AULAS_ANALITICO, index=False)
    
    logging.info("Pré-processamento do analítico concluído.")
    return {"message": "Relatórios extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}