import logging
import pandas as pd

from datetime import datetime

from app.services.sistema_banco_de_dados.page_info.page_info import PATH_ANALITICO

# Define o caminho dos arquivos
relative_path_modulacoes = r"tmp/analitico_modulacoes.csv"
relative_path_unidades = r"tmp/analitico_unidades.csv"
relative_path_coordenacoes = r"tmp/analitico_coordenacoes.csv"
relative_path_muncipios = r"tmp/analitico_municipios.csv"
relative_path_vinculos = r"tmp/analitico_vinculos.csv"
relative_path_servidores = r"tmp/analitico_servidores.csv"
relative_path_aulas = r"tmp/analitico_aulas.csv"


def _renomear_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Renomeia as colunas do DataFrame.

    Args:
        df (pd.DataFrame): DataFrame a ser renomeado.

    Returns:
        pd.DataFrame: DataFrame renomeado.
    """

    logging.info("Iniciando renomeação de colunas.")
    df = df.rename(columns={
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

    logging.info("Colunas renomeadas.")
    return df


def _extraindo_relatorios(df: pd.DataFrame) -> tuple:
    """
    Extrai relatórios do DataFrame.

    Args:
        df (pd.DataFrame): DataFrame a ser processado.

    Returns:
        tuple: Tupla contendo os DataFrames de modulações, unidades, coordenações regionais, municípios, vínculos, servidores e aulas.
    """

    logging.info("Iniciando extração de dados.")

    logging.info("Substituindo valores nulos.")
    df = df.replace({pd.NA: None, '': None, "-": None})

    logging.info("Filtrando modulações aprovadas pela centralizada.")
    df = df[df["situacao_modulacao"] == "Modulado Centralizada"]

    logging.info("Removendo gratificações.")
    df = df[~df['cpf'].isna()]
    df = df[~df['relatorio'].str.contains('GRATIFICAÇÃO')]

    logging.info("Convertendo formato das datas.")
    df['data_inicio_cargo'] = df['data_inicio_cargo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_inicio_funcao'] = df['data_inicio_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_termino_funcao'] = df['data_termino_funcao'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)

    logging.info("Padronizando nome dos municípios e coordenações regionais.")
    df['coordenacao_regional'] = df['coordenacao_regional'].str.upper()
    df['coordenacao_regional'] = df['coordenacao_regional'].replace({'CENTRO DE ATEND. ED. FLORECER': 'CENTRO DE ATEND. ED. FLORESCER'})
    df['municipio'] = df['municipio'].str.upper()

    logging.info("Extraindo unidades.")
    unidades = df[['coordenacao_regional', 'municipio', 'mdl', 'inep', 'lotacao', 'caracteristica']].drop_duplicates()

    logging.info("Extraindo coordenações regionais.")
    coordenacoes = unidades[['coordenacao_regional']].drop_duplicates()
    coordenacoes = coordenacoes.rename(columns={'coordenacao_regional': 'nome'})

    logging.info("Extraindo municípios.")
    municipios = unidades[['municipio', 'coordenacao_regional']]
    municipios = municipios.rename(columns={'municipio': 'nome'})
    municipios["nome"] = municipios["nome"].str.strip()
    municipios = municipios.drop_duplicates(subset=['nome'], keep='first')

    logging.info("Extraindo vínculos.")
    vinculos = df[['vinculo', 'cpf', 'situacao_vinculo', 'cargo_id', 'data_inicio_cargo']].drop_duplicates()
    vinculos = vinculos[vinculos['situacao_vinculo'] != 'SEM VÍNCULO SEGPLAN']
    vinculos['source'] = 'analitico'

    logging.info("Extraindo servidores.")
    servidores = df[['cpf', 'nome']].drop_duplicates()

    logging.info("Extraindo modulações.")
    modulacoes = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'tipo_carga_horaria', 'carga_horaria', 'data_inicio_funcao', 'data_termino_funcao']].copy() # É necessário buscar os CPFs além dos vínculos porque há servidores sem vínculo.
    modulacoes = modulacoes.rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_termino'})

    logging.info("Convertendo cargas horárias em hora-aula para hora-relógio.")
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].replace({None: 0})
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].astype('float')
    modulacoes.loc[modulacoes['tipo_carga_horaria'] == 'Aula', 'carga_horaria'] = modulacoes[modulacoes['tipo_carga_horaria'] == 'Aula']['carga_horaria'] / 0.8
    modulacoes = modulacoes.drop(columns=['tipo_carga_horaria'])

    logging.info("Extraindo aulas.")
    aulas = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'serie', 'turma', 'integral', 'turno', 'inep', 'codigo_disciplina', 'disciplina', 'carga_horaria', 'tipo_carga_horaria', 'substituicao', 'data_inicio_funcao', 'data_termino_funcao', 'situacao_modulacao', 'tipo_relatorio_agrupado', 'relatorio']]
    aulas = aulas.rename(columns={'data_inicio_funcao': 'data_inicio', 'data_termino_funcao': 'data_termino'})
    aulas = aulas[aulas['tipo_relatorio_agrupado'].str.contains('Regentes')] # Filtra apenas as regências
    aulas = aulas.drop(columns=['tipo_relatorio_agrupado', 'relatorio']) # Remove colunas desnecessárias

    return modulacoes, unidades, coordenacoes, municipios, vinculos, servidores, aulas


def preprocessar_analitico() -> None:
    """
    Função para pré-processar o analítico.

    - Extrai sub-relatórios do analítico e Escola Estrutura e salva em arquivos CSV.
    """

    logging.info("Carregando dados.")
    df = pd.read_excel(PATH_ANALITICO, dtype="str")

    logging.info("Renomeando colunas.")
    df = _renomear_colunas(df)

    logging.info("Extraindo relatórios.")
    modulacoes, unidades, coordenacoes, municipios, vinculos, servidores, aulas = _extraindo_relatorios(df)

    logging.info("Salvando dados.")
    modulacoes.to_csv(relative_path_modulacoes, index=False)
    unidades.to_csv(relative_path_unidades, index=False)
    coordenacoes.to_csv(relative_path_coordenacoes, index=False)
    municipios.to_csv(relative_path_muncipios, index=False)
    vinculos.to_csv(relative_path_vinculos, index=False)
    servidores.to_csv(relative_path_servidores, index=False)
    aulas.to_csv(relative_path_aulas, index=False)
    
    logging.info("Pré-processamento concluído.")
    return {"message": "Relatórios extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}