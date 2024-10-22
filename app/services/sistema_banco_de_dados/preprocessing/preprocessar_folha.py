import logging
import pandas as pd

from datetime import datetime

from app.services.sistema_banco_de_dados.webscraping.buscar_folha import relative_path_txt_arquivo_completo, relative_path_zip_arquivo_completo_sem_vinculo
from app.services.sistema_banco_de_dados.webscraping.buscar_cargos import relative_path_cargos

# Define o caminho relativo dos arquivos
relative_path_servidores = "tmp/folha_servidores.csv"
relative_path_vinculos = "tmp/folha_vinculos.csv"


def _renomear_colunas(df_servidores: pd.DataFrame, df_sem_vinculo: pd.DataFrame) -> pd.DataFrame:
    """
    Renomeia as colunas do DataFrame.

    Args:
        df_servidores (pd.DataFrame): DataFrame dos servidores.
        df_sem_vinculo (pd.DataFrame): DataFrame dos servidores sem vínculo.

    Returns:
        pd.DataFrame: DataFrame renomeado.
    """

    logging.info("Iniciando renomeação de colunas.")
    df_servidores = df_servidores.rename(columns={
        "IDEN VÍNCULO": "vinculo",
        "CPF": "cpf",
        "NOME SERVIDOR": "nome",
        "DATA NASCIMENTO": "data_nascimento",
        "SEXO DO SERVIDOR": "sexo",
        "RG": "rg",
        "GRAU INSTRUÇÃO SERVIDOR": "escolaridade",
        "NOME MAE": "nome_mae",
        "EMAIL": "email",
        "EMAIL 2": "email_2",
        "DDD": "ddd",
        "TELEFONE": "telefone",
        "TELEFONE 2": "telefone_2",
        "TIPO LOGRADOURO": "tipo_logradouro",
        "NOME LOGRADOURO": "nome_logradouro",
        "INFORMAÇÃO COMPLEMENTAR": "informacao_complementar",
        "NUM. IMÓVEL": "numero_imovel",
        "QUADRA": "quadra",
        "LOTE": "lote",
        "BAIRRO": "bairro",
        "MUNICÍPIO": "municipio",
        "UF": "uf",
        "CEP": "cep",
        "DESC SIT ESP VINCULO": "situacao_vinculo",
        "DESC CARGO EFETIVO": "cargo_efetivo",
        "DATA EXERCÍCIO CARGO EFETIVO": "data_exercicio_cargo_efetivo",
        "DATA EXCLUSÃO CARGO EFETIVO": "data_exclusao_cargo_efetivo",
        "DESC CARGO COMISSIONADO": "cargo_comissionado",
        "DATA EXERCÍCIO CARGO COMISSIONADO": "data_exercicio_cargo_comissionado",
        "DATA EXCLUSÃO CARGO COMISSIONADO": "data_exclusao_cargo_comissionado",
        "DESC CARGO CONTRATO TEMPORÁRIO": "cargo_contrato_temporario",
        "DATA EXERCÍCIO CARGO CONTRATO TEMPORÁRIO": "data_exercicio_cargo_contrato_temporario",
        "DATA EXCLUSÃO CARGO CONTRATO TEMPORÁRIO": "data_exclusao_cargo_contrato_temporario",
    })

    df_sem_vinculo = df_sem_vinculo.rename(columns={
        "CPF": "cpf",
        "NOME PESSOA SEM VÍNCULO": "nome",
        "DATA NASCIMENTO": "data_nascimento",
        "TIPO PESSOA SEM VÍNCULO": "situacao_vinculo",
        "DATA INÍCIO CONTRATO": "data_inicio_contrato_sem_vinculo",
        "DATA TÉRMINO CONTRATO": "data_termino_contrato_sem_vinculo",
        "SEXO": "sexo",
        "RG": "rg",
        "GRAU INSTRUÇÃO PESSOA SEM VÍNCULO": "escolaridade",
        "NOME MÃE": "nome_mae",
        # "E-MAIL": "email",                                        # Não possui nenhuma informação nessa coluna
        # "E-MAIL 2": "email_2",                                    # Não possui nenhuma informação nessa coluna
        # "NUMERO TELEFONE": "telefone",                            # Não possui nenhuma informação nessa coluna
        # "NUMERO TELEFONE 2": "telefone_2",                        # Não possui nenhuma informação nessa coluna
        "NOME DO MUNICÍPIO DA LOTAÇÃO": "municipio",                # NOME DO MUNICÍPIO DA LOTAÇÃO é o município que o servidor mora e não o município da lotação
        "TIPO DE LOGRADOURO": "tipo_logradouro",
        "NOME DO LOGRADOURO": "nome_logradouro",
        "INFORMAÇÕES COMPLEMENTAR": "informacao_complementar",
        "NUMERO IMÓVEL": "numero_imovel",
        "NOME QUADRA": "quadra",
        "NOME LOTE": "lote",
        "NOME BAIRRO": "bairro",
        "NUMERO CEP": "cep",
    })
    logging.info("Colunas renomeadas.")

    return df_servidores, df_sem_vinculo


def _extraindo_relatorios(df_servidores: pd.DataFrame, df_sem_vinculo: pd.DataFrame, df_cargos: pd.DataFrame) -> tuple:
    """
    Extrai relatórios do DataFrame.

    Args:
        df_servidores (pd.DataFrame): DataFrame dos servidores.
        df_sem_vinculo (pd.DataFrame): DataFrame dos servidores sem vínculo.
        df_cargos (pd.DataFrame): DataFrame dos cargos.

    Returns:
        tuple: Tupla contendo os DataFrames de servidores e vínculos.
    """

    logging.info("Iniciando extração de dados.")

    logging.info("Substituindo valores nulos.")
    df_servidores = df_servidores.replace({pd.NA: None, '': None, "-": None})
    df_sem_vinculo = df_sem_vinculo.replace({pd.NA: None, '': None, "-": None})

    logging.info("Convertendo formato das datas.")
    df_servidores['data_nascimento'] = df_servidores['data_nascimento'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_efetivo'] = df_servidores['data_exercicio_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_efetivo'] = df_servidores['data_exclusao_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_comissionado'] = df_servidores['data_exercicio_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_comissionado'] = df_servidores['data_exclusao_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_contrato_temporario'] = df_servidores['data_exercicio_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_contrato_temporario'] = df_servidores['data_exclusao_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_nascimento'] = df_sem_vinculo['data_nascimento'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_inicio_contrato_sem_vinculo'] = df_sem_vinculo['data_inicio_contrato_sem_vinculo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_termino_contrato_sem_vinculo'] = df_sem_vinculo['data_termino_contrato_sem_vinculo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    
    logging.info("Extraindo dados pessoais.")
    servidores = df_servidores[["cpf", "nome",  "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "ddd", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep",]].copy().drop_duplicates()
    pessoas_sem_vinculo = df_sem_vinculo[["cpf", "nome",  "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "cep",]].copy()
    servidores = pd.concat([servidores, pessoas_sem_vinculo], ignore_index=True)
    servidores['telefone'] = servidores['ddd'] + servidores['telefone']
    servidores['telefone_2'] = servidores['ddd'] + servidores['telefone_2']
    servidores = servidores.drop(columns=['ddd'])

    logging.info("Extraindo informações de vínculo.")
    vinculos = df_servidores[["vinculo", "cpf", "situacao_vinculo", "cargo_efetivo", "data_exercicio_cargo_efetivo", "data_exclusao_cargo_efetivo", "cargo_comissionado", "data_exercicio_cargo_comissionado", "data_exclusao_cargo_comissionado", "cargo_contrato_temporario", "data_exercicio_cargo_contrato_temporario", "data_exclusao_cargo_contrato_temporario",]].copy()
    pessoas_sem_vinculo = df_sem_vinculo[["cpf", "situacao_vinculo", "data_inicio_contrato_sem_vinculo", "data_termino_contrato_sem_vinculo"]].copy()
    vinculos = pd.concat([vinculos, pessoas_sem_vinculo], ignore_index=True)

    logging.info("Organizando a relação de cargos do arquivo completo.")
    vinculos['data_inicio'] = None
    vinculos['data_fim'] = None
    vinculos['cargo'] = None

    # Itera sobre o DataFrame para organizar os cargos efetivos, comissionados e contratos temporários
    for index, row in vinculos.iterrows():

        # Verifica se o servidor possui cargo efetivo
        if row['cargo_efetivo']:
            vinculos.loc[index, 'data_inicio'] = row['data_exercicio_cargo_efetivo']
            vinculos.loc[index, 'data_fim'] = row['data_exclusao_cargo_efetivo']
            vinculos.loc[index, 'cargo'] = row['cargo_efetivo']

        # Verifica se o servidor possui cargo comissionado
        elif row['cargo_comissionado']:
            vinculos.loc[index, 'data_inicio'] = row['data_exercicio_cargo_comissionado']
            vinculos.loc[index, 'data_fim'] = row['data_exclusao_cargo_comissionado']
            vinculos.loc[index, 'cargo'] = row['cargo_comissionado']

        # Verifica se o servidor possui contrato temporário
        elif row['cargo_contrato_temporario']:
            vinculos.loc[index, 'data_inicio'] = row['data_exercicio_cargo_contrato_temporario']
            vinculos.loc[index, 'data_fim'] = row['data_exclusao_cargo_contrato_temporario']
            vinculos.loc[index, 'cargo'] = row['cargo_contrato_temporario']

        # Verifica se o servidor é da relação de servidores sem vínculo
        elif row['data_inicio_contrato_sem_vinculo']:
            vinculos.loc[index, 'data_inicio'] = row['data_inicio_contrato_sem_vinculo']
            vinculos.loc[index, 'data_fim'] = row['data_termino_contrato_sem_vinculo']

    # Busca o ID do cargo no DataFrame de cargos
    vinculos = vinculos.merge(df_cargos[['descricao', 'id']], left_on='cargo', right_on='descricao', how='left').drop(columns=['descricao']).rename(columns={'id': 'cargo_id'})

    # Remove as colunas de cargos efetivos, comissionados e contratos temporários
    vinculos = vinculos.drop(columns=["cargo", "cargo_efetivo", "data_exercicio_cargo_efetivo", "data_exclusao_cargo_efetivo", "cargo_comissionado", "data_exercicio_cargo_comissionado", "data_exclusao_cargo_comissionado", "cargo_contrato_temporario", "data_exercicio_cargo_contrato_temporario", "data_exclusao_cargo_contrato_temporario", "data_inicio_contrato_sem_vinculo", "data_termino_contrato_sem_vinculo",])

    # Retorna os DataFrames de servidores e vínculos
    return servidores, vinculos


def preprocessar_folha() -> None:
    """
    Função para pré-processar o analítico.

    - Extrai sub-relatórios do analítico e Escola Estrutura e salva em arquivos CSV.
    """

    logging.info("Carregando dados.")
    df_servidores = pd.read_csv(relative_path_txt_arquivo_completo, skiprows=1, sep=';', encoding='latin1', dtype='str')
    df_sem_vinculo = pd.read_csv(relative_path_zip_arquivo_completo_sem_vinculo, skiprows=1, sep=';', encoding='latin1', dtype='str')
    df_cargos = pd.read_excel(relative_path_cargos, dtype='str')

    logging.info("Renomeando colunas.")
    df_servidores, df_sem_vinculo = _renomear_colunas(df_servidores, df_sem_vinculo)

    logging.info("Extraindo relatórios.")
    servidores, vinculos = _extraindo_relatorios(df_servidores, df_sem_vinculo, df_cargos)

    logging.info("Salvando dados.")
    servidores.to_csv("tmp/folha_servidores.csv", index=False)
    vinculos.to_csv("tmp/folha_vinculos.csv", index=False)
    
    logging.info("Pré-processamento concluído.")
    return {"message": "Relatórios extraídos com sucesso."}