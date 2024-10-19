import logging
import pandas as pd

from datetime import datetime

from app.services.sistema_banco_de_dados.webscraping.buscar_analitico import relative_path

def __renomear_colunas(df: pd.DataFrame) -> pd.DataFrame:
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
        "CÓDIGO CARGO": "id_cargo",
        "NOME CARGO": "cargo",
        "DATA INÍCIO CARGO": "data_inicio_cargo",
        "DATA INÍCIO": "data_inicio",
        "DATA TERMINO": "data_termino",
        "RELATÓRIO": "relatorio",
        "TIPO RELATÓRIO": "tipo_relatorio",
        "TIPO RELATÓRIO AGRUPADO": "tipo_relatorio_agrupado",
        "SITUAÇÃO MODULAÇÃO": "situacao_modulacao",
    })

    logging.info("Colunas renomeadas.")
    return df


def __extraindo_relatorios(df: pd.DataFrame) -> tuple:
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

    logging.info("Convertendo formato das datas.")
    df['data_inicio'] = df['data_inicio'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_termino'] = df['data_termino'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)

    logging.info("Filtrando modulações aprovadas pela centralizada.")
    df = df[df["situacao_modulacao"] == "Modulado Centralizada"]

    logging.info("Removendo gratificações.")
    df = df[~df['cpf'].isna()]
    df = df[~df['relatorio'].str.contains('GRATIFICAÇÃO')]

    logging.info("Extraindo unidades.")
    unidades = df[['coordenacao_regional', 'municipio', 'mdl', 'inep', 'lotacao', 'caracteristica']].drop_duplicates()

    logging.info("Extraindo coordenações regionais.")
    coordenacoes = unidades['coordenacao_regional'].drop_duplicates()

    logging.info("Extraindo municípios.")
    municipios = unidades['municipio'].drop_duplicates()

    logging.info("Extraindo vínculos.")
    vinculos = df[['vinculo', 'situacao_vinculo', 'cpf', 'nome', 'id_cargo', 'cargo', 'data_inicio_cargo']].drop_duplicates()

    logging.info("Extraindo servidores.")
    servidores = vinculos[['cpf', 'nome']].drop_duplicates()

    logging.info("Extraindo modulações.")
    modulacoes = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'tipo_carga_horaria', 'carga_horaria', 'data_inicio', 'data_termino']].copy() # É necessário buscar os CPFs além dos vínculos porque há servidores sem vínculo.

    logging.info("Convertendo cargas horárias em hora-aula para hora-relógio.")
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].replace({None: 0})
    modulacoes['carga_horaria'] = modulacoes['carga_horaria'].astype('float')
    modulacoes.loc[modulacoes['tipo_carga_horaria'] == 'Aula', 'carga_horaria'] = modulacoes[modulacoes['tipo_carga_horaria'] == 'Aula']['carga_horaria'] / 0.8
    modulacoes = modulacoes.drop(columns=['tipo_carga_horaria'])

    logging.info("Extraindo aulas.")
    aulas = df[['vinculo', 'cpf', 'id_funcao', 'mdl', 'serie', 'turma', 'integral', 'turno', 'inep', 'codigo_disciplina', 'disciplina', 'carga_horaria', 'tipo_carga_horaria', 'substituicao', 'data_inicio', 'data_termino', 'situacao_modulacao', 'tipo_relatorio_agrupado', 'relatorio']]
    aulas = aulas[aulas['tipo_relatorio_agrupado'].str.contains('Regentes')] # Filtra apenas as regências
    aulas = aulas.drop(columns=['tipo_relatorio_agrupado', 'relatorio']) # Remove colunas desnecessárias

    return modulacoes, unidades, coordenacoes, municipios, vinculos, servidores, aulas


def preprocessar_analitico() -> None:
    """
    Função para pré-processar o analítico.

    - Extrai sub-relatórios do analítico e Escola Estrutura e salva em arquivos CSV.
    """

    logging.info("Carregando dados.")
    df = pd.read_excel(relative_path, dtype="str")

    logging.info("Renomeando colunas.")
    df = __renomear_colunas(df)

    logging.info("Extraindo relatórios.")
    modulacoes, unidades, coordenacoes, municipios, vinculos, servidores, aulas = __extraindo_relatorios(df)

    logging.info("Salvando dados.")
    modulacoes.to_csv("tmp/analitico_modulacoes.csv", index=False)
    unidades.to_csv("tmp/analitico_unidades.csv", index=False)
    coordenacoes.to_csv("tmp/analitico_coordenacoes.csv", index=False)
    municipios.to_csv("tmp/analitico_municipios.csv", index=False)
    vinculos.to_csv("tmp/analitico_vinculos.csv", index=False)
    servidores.to_csv("tmp/analitico_servidores.csv", index=False)
    aulas.to_csv("tmp/analitico_aulas.csv", index=False)
    
    logging.info("Pré-processamento concluído.")
    return {"message": "Relatórios extraídos com sucesso."}