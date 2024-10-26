# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime

# Imports de terceiros
import pandas as pd

# Imports locais
from app.services.sistema_banco_de_dados.page_info.page_info import (
    PATH_ANALITICO,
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
        "SÉRIE": "serie",
        "TURMA": "turma",
        "INTEGRAL": "integral",
        "TURNO": "turno",
        "CÓDIGO DISCIPLINA": "codigo_disciplina",
        "DISCIPLINA": "disciplina",
        "SUBSTITUIÇÃO": "substituicao",
        "TIPO CH": "tipo_carga_horaria",
        "CH SERVIDOR": "carga_horaria",
        "CPF SERVIDOR": "cpf",
        "NOME SERVIDOR": "nome",
        "VÍNCULO": "vinculo",
        "SITUAÇÃO DO VÍNCULO": "situacao_vinculo",
        "CÓDIGO DA FUNÇÃO": "id_funcao",
        "FUNÇÃO": "funcao",
        "TIPO DE FUNÇÃO": "tipo_funcao",
        "CÓDIGO CARGO": "cargo_id",
        "NOME CARGO": "cargo",
        "DATA INÍCIO CARGO": "data_inicio_cargo",
        "DATA INÍCIO": "data_inicio_funcao",
        "DATA TERMINO": "data_termino_funcao",
        "RELATÓRIO": "relatorio",
        "TIPO RELATÓRIO": "tipo_relatorio",
        "TIPO RELATÓRIO AGRUPADO": "tipo_relatorio_agrupado",
        "SITUAÇÃO MODULAÇÃO": "situacao_modulacao",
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

    # Filtra apenas modulações aprovadas pela centralizada
    df = df[df["situacao_modulacao"] == "Modulado Centralizada"]

    # Converte datas para o formato correto
    df['data_inicio_cargo'] = df['data_inicio_cargo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_inicio_funcao'] = df['data_inicio_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_termino_funcao'] = df['data_termino_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)

    logging.info("Extraindo aulas.")
    aulas = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'serie', 'turma', 'integral', 'turno', 'inep', 'codigo_disciplina', 'disciplina', 'carga_horaria', 'tipo_carga_horaria', 'substituicao', 'data_inicio_funcao', 'data_termino_funcao', 'situacao_modulacao', 'tipo_relatorio_agrupado', 'relatorio']]
    aulas = aulas.rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_termino'})
    aulas = aulas[aulas['tipo_relatorio_agrupado'].str.contains('Regentes')] # Filtra apenas as regências
    aulas = aulas.drop(columns=['tipo_relatorio_agrupado', 'relatorio']) # Remove colunas desnecessárias

    # Remove as modulações sem CPF
    df = df[~df['cpf'].isna()]

    # Remove as gratificações
    df = df[~df['relatorio'].str.contains('GRATIFICAÇÃO')]

    # Padronizando nomes de coordenacoes regionais e municípios
    df['coordenacao_regional'] = df['coordenacao_regional'].str.upper()
    df['coordenacao_regional'] = df['coordenacao_regional'].replace({'CENTRO DE ATEND. ED. FLORECER': 'CENTRO DE ATEND. ED. FLORESCER'})
    df['municipio'] = df['municipio'].str.upper().str.strip()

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

    logging.info("Extraindo vínculos.")
    vinculos = df[['vinculo', 'cpf', 'situacao_vinculo', 'cargo_id', 'data_inicio_cargo', 'data_inicio_funcao', 'data_termino_funcao']].drop_duplicates()
    sem_vinculos = vinculos[vinculos['situacao_vinculo'] == 'SEM VÍNCULO SEGPLAN'].drop(columns=['data_inicio_cargo']).rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_fim'}) # Separa servidores sem vínculo com a seduc
    vinculos = vinculos[vinculos['situacao_vinculo'] != 'SEM VÍNCULO SEGPLAN'].drop(columns=['data_inicio_funcao', 'data_termino_funcao']).rename(columns={'data_inicio_cargo': 'data_inicio'})                 # Separa servidores com vínculo com a seduc
    sem_vinculos['source'] = 'analitico'                                                                                                                                                                        # Adiciona a fonte dos dados para posterior comparação
    vinculos['source'] = 'analitico'                                                                                                                                                                            # Adiciona a fonte dos dados para posterior comparação

    logging.info("Extraindo servidores.")
    servidores = df[['cpf', 'nome']].drop_duplicates()

    logging.info("Extraindo modulações.")
    modulacoes = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'tipo_carga_horaria', 'carga_horaria', 'data_inicio_funcao', 'data_termino_funcao']].copy()                                                          # É necessário buscar os CPFs além dos vínculos porque há servidores sem vínculo.
    modulacoes = modulacoes.rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_termino'})

    # Converte a carga horária de aula para hora-relógio para as modulações
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].replace({None: 0})
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].astype('float')
    modulacoes.loc[modulacoes['tipo_carga_horaria'] == 'Aula', 'carga_horaria'] = modulacoes[modulacoes['tipo_carga_horaria'] == 'Aula']['carga_horaria'] / 0.8
    modulacoes = modulacoes.drop(columns=['tipo_carga_horaria'])

    # Retorna os DataFrames
    return modulacoes, unidades, coordenacoes, municipios, servidores, aulas, vinculos, sem_vinculos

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
    modulacoes, unidades, coordenacoes, municipios, servidores, aulas, vinculos, sem_vinculos = _extraindo_relatorios(df)

    logging.info("Salvando relatórios extraídos do analítico.")
    modulacoes.to_excel(PATH_MODULACOES_ANALITICO, index=False)
    unidades.to_excel(PATH_UNIDADES_ANALITICO, index=False)
    coordenacoes.to_excel(PATH_COORDENACOES_REGIONAIS_ANALITICO, index=False)
    municipios.to_excel(PATH_MUNICIPIOS_ANALITICO, index=False)
    vinculos.to_excel(PATH_VINCULOS_ANALITICO, index=False)
    servidores.to_excel(PATH_SERVIDORES_ANALITICO, index=False)
    aulas.to_excel(PATH_AULAS_ANALITICO, index=False)
    sem_vinculos.to_excel(PATH_SEM_VINCULOS_ANALITICO, index=False)
    
    logging.info("Pré-processamento do analítico concluído.")
    return {"message": "Relatórios extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}