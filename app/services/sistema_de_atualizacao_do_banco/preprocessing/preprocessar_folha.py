# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    PATH_FOLHA,
    PATH_RUBRICAS, 
    PATH_SERVIDORES_FOLHA,
    PATH_UNIDADES, 
    PATH_VINCULOS_FOLHA, 
    PATH_CARGOS, 
    PATH_FOLHA_SEM_VINCULOS, 
    PATH_CONTRATOS_SEM_VINCULOS_FOLHA,
    PATH_RUBRICAS_SERVIDORES,
    PATH_RUBRICAS_SEM_VINCULOS,
    PATH_CARGAS_HORARIAS_FOLHA
)

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _renomear_colunas(df_servidores: pd.DataFrame, df_sem_vinculo: pd.DataFrame) -> pd.DataFrame:
    """
    Renomeia as colunas do DataFrame.

    Args:
        df_servidores (pd.DataFrame): DataFrame dos servidores.
        df_sem_vinculo (pd.DataFrame): DataFrame dos servidores sem vínculo.

    Returns:
        pd.DataFrame: DataFrame renomeado.
    """

    if "R100046VENCIMENTO EFETIVO" in df_servidores.columns:
        df_servidores["vencimento"] = df_servidores["R100046VENCIMENTO EFETIVO"]

    df_servidores = df_servidores.rename(columns={
        "REFERENCIA": "referencia",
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
        "UNID ADM DE LOTAÇÃO": "unidade",
        "MUNICÍPIO LOTAÇÃO": "municipio_unidade",
        "CH CÁLCULO": "ch_mensal",
        "NÍVEL SALARIAL CARGO EFETIVO": "letra",
        # "R100046VENCIMENTO EFETIVO": "vencimento",
        "COD GRUPO CARGO EFETIVO": "cod_grupo_cargo_efetivo",
    })

    df_sem_vinculo = df_sem_vinculo.rename(columns={
        "REFERENCIA": "referencia",
        "CPF": "cpf",
        "NOME PESSOA SEM VÍNCULO": "nome",
        "DATA NASCIMENTO": "data_nascimento",
        "TIPO PESSOA SEM VÍNCULO": "situacao_vinculo",
        "DATA INÍCIO CONTRATO": "data_inicio",
        "DATA TÉRMINO CONTRATO": "data_fim",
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

    return df_servidores, df_sem_vinculo


def _extraindo_relatorios(df_servidores, df_sem_vinculo, df_cargos, df_rubricas, df_unidades) -> tuple:
    """
    Extrai relatórios do DataFrame.

    Args:
        df_servidores (pd.DataFrame): DataFrame dos servidores.
        df_sem_vinculo (pd.DataFrame): DataFrame dos servidores sem vínculo.
        df_cargos (pd.DataFrame): DataFrame dos cargos.

    Returns:
        tuple: Tupla contendo os DataFrames de servidores e vínculos.
    """

    # Substitui os valores nulos por None
    df_servidores = df_servidores.replace({pd.NA: None, '': None, "-": None})
    df_sem_vinculo = df_sem_vinculo.replace({pd.NA: None, '': None, "-": None})
    df_servidores['cargo_contrato_temporario'] = df_servidores['cargo_contrato_temporario'].str.replace('\x96', '–', regex=False)

    # Converte as datas para o formato correto
    df_servidores['data_nascimento'] = df_servidores['data_nascimento'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_efetivo'] = df_servidores['data_exercicio_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_efetivo'] = df_servidores['data_exclusao_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_comissionado'] = df_servidores['data_exercicio_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_comissionado'] = df_servidores['data_exclusao_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exercicio_cargo_contrato_temporario'] = df_servidores['data_exercicio_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_servidores['data_exclusao_cargo_contrato_temporario'] = df_servidores['data_exclusao_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_nascimento'] = df_sem_vinculo['data_nascimento'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_inicio'] = df_sem_vinculo['data_inicio'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df_sem_vinculo['data_fim'] = df_sem_vinculo['data_fim'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    
    # Quebra a referência de 82024, 122024 em mês e ano
    df_servidores['ano'] = df_servidores['referencia'].apply(lambda x: x[-4:])
    df_servidores['mes'] = df_servidores['referencia'].apply(lambda x: x[:-4])

    df_sem_vinculo['ano'] = df_sem_vinculo['referencia'].apply(lambda x: x[-4:])
    df_sem_vinculo['mes'] = df_sem_vinculo['referencia'].apply(lambda x: x[:-4])

    # Formata os telefones
    df_servidores['telefone'] = df_servidores['ddd'] + df_servidores['telefone']
    df_servidores['telefone_2'] = df_servidores['ddd'] + df_servidores['telefone_2']

    logging.info("Extraindo dados dos servidores.")
    servidores = df_servidores[["cpf", "nome",  "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep",]].copy().drop_duplicates()
    pessoas_sem_vinculo = df_sem_vinculo[["cpf", "nome",  "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "cep",]].copy()
    servidores = pd.concat([servidores, pessoas_sem_vinculo], ignore_index=True)

    logging.info("Extraindo vínculos.")

    # Separa dados de servidores sem vínculo
    pessoas_sem_vinculo = df_sem_vinculo[["cpf", "situacao_vinculo", "data_inicio", "data_fim"]].copy()

    # Adiciona origem dos dados para posterior comparação
    pessoas_sem_vinculo['source'] = 'folha'

    # Separando dados de servidores com vínculo
    vinculos = df_servidores[["vinculo", "cpf", "situacao_vinculo", "cargo_efetivo", "data_exercicio_cargo_efetivo", "data_exclusao_cargo_efetivo", "cargo_comissionado", "data_exercicio_cargo_comissionado", "data_exclusao_cargo_comissionado", "cargo_contrato_temporario", "data_exercicio_cargo_contrato_temporario", "data_exclusao_cargo_contrato_temporario", "unidade", "municipio_unidade", "ch_mensal", "letra"]].copy()
    
    # Trata o nome das unidades
    vinculos["unidade"] = vinculos["unidade"].str.replace(r'\s+', ' ', regex=True)
    vinculos["municipio_unidade"] = vinculos["municipio_unidade"].replace({"SAO JOAO D ALIANCA": "SAO JOAO D´ALIANCA",
                                                                           "SITIO D ABADIA": "SITIO D´ABADIA"})
    vinculos["unidade"] = vinculos["unidade"].replace({"C.E. DOM ABEL S.U.": "C.E. DOM ABEL (S.U.)",
                                                       "C. E.DR DORIVAL BRANDÃO DE ANDRADE": "C. E.DRº DORIVAL BRANDÃO DE ANDRADE",
                                                       "C.E. FREDERICO BERNARDES RABELO": "C.E. FREDERICO BERNARDES RABELO",
                                                       "GERÊNCIA DE TRANSPORTE ESCOLAR LOGÍSTICA E SERVIÇOS": "GERÊNCIA DE TRANSPORTE ESCOLAR, LOGÍSTICA E SERVIÇOS",
                                                       "E.E. DE ARTULÃNDIA": "COLÉGIO ESTADUAL DE EDUCAÇÃO DO CAMPO DE ARTULÂNDIA",
                                                       "C.E. HERTA LEYSER O DWYER": "C.E. HERTA LEYSER O'DWYER",
                                                       "CENTRO DE EDUCAÇÃO DE JOVENS E ADULTOS PROF ALZIRA DE SOUZA CAMPOS": "CENTRO DE EDUCAÇÃO DE JOVENS E ADULTOS PROFª ALZIRA DE SOUZA CAMPOS",
                                                       "C.E. DOM ABEL S.P.L.": "C.E. DOM ABEL (S.P.L.)",
                                                       "E.E. DR ANTÔNIO DI RAMOS CAIADO": "E.E. DRº ANTÔNIO DI RAMOS CAIADO",
                                                       "LYCEU DE GOIÂNIA": "CENTRO DE ENSINO EM PERÍODO INTEGRAL BILÍNGUE LYCEU DE GOIÂNIA",
                                                       "C.E. DR ANTÔNIO RAIMUNDO GOMES DA FROTA": "C.E. DRº ANTÔNIO RAIMUNDO GOMES DA FROTA",
                                                       "C. E. DR MARCO AURELIO": "C. E. DRº MARCO AURELIO",
                                                       "COORDENAÇÃO PEDAGÓGICA DE DESPORTO ARTE E EDUCAÇÃO": "COORDENAÇÃO PEDAGÓGICA DE DESPORTO, ARTE E EDUCAÇÃO",
                                                       "CENTRO DE ATENDIMENTO EDUCACIONAL DE BELA VISTA DE GOIAS PESTALOZZI": "CENTRO DE ATENDIMENTO EDUCACIONAL DE BELA VISTA DE GOIAS (PESTALOZZI)",
                                                       "CENTRO DE ESTUDOS PESQUISA E FORMAÇÃO DOS PROFISSIONAIS DA EDUCAÇÃO": "CENTRO DE ESTUDOS, PESQUISA E FORMAÇÃO DOS PROFISSIONAIS DA EDUCAÇÃO",
                                                       "C.E. D GENOVEVA REZENDE CARNEIRO": "C.E. Dª GENOVEVA REZENDE CARNEIRO",
                                                       "COLÉGIO ESTADUAL VALDERI SANTOS MIMI": "COLÉGIO ESTADUAL VALDERI SANTOS (MIMI)",
                                                       "GERÊNCIA DE EDUCAÇÃO DO CAMPO INDÍGENA E QUILOMBOLA": "GERÊNCIA DE EDUCAÇÃO DO CAMPO, INDÍGENA E QUILOMBOLA",
                                                       "SUPERINTENDÊNCIA DE DESPORTO EDUCACIONAL ARTE E EDUCAÇÃO": "SUPERINTENDÊNCIA DE DESPORTO EDUCACIONAL, ARTE E EDUCAÇÃO"})
    vinculos.loc[(vinculos["unidade"] == "E.E. SANTA TEREZINHA") & (vinculos["municipio_unidade"] == "ITAPACI"), "unidade"] = "CENTRO DE ENSINO EM PERÍODO INTEGRAL SANTA TEREZINHA"

    # Pega o MDL da unidade
    vinculos = vinculos.merge(df_unidades[["mdl", "nome_folha", "municipio"]], how="left", left_on=["unidade", "municipio_unidade"], right_on=["nome_folha", "municipio"])
    vinculos = vinculos.drop(columns=["nome_folha", "municipio", "unidade", "municipio_unidade"])

    # Adiciona origem dos dados para posterior comparação
    vinculos['source'] = 'folha'

    # Cria colunas para consolidar os dados de diferentes tipos de vínculos (efetivos, comissionados e contratos)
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

    # Busca o ID do cargo no DataFrame de cargos
    vinculos = vinculos.merge(df_cargos[['descricao', 'id']], left_on='cargo', right_on='descricao', how='left').drop(columns=['descricao']).rename(columns={'id': 'cargo_id'})

    # Remove as colunas de cargos efetivos, comissionados e contratos temporários
    vinculos = vinculos.drop(columns=["cargo", "cargo_efetivo", "data_exercicio_cargo_efetivo", "data_exclusao_cargo_efetivo", "cargo_comissionado", "data_exercicio_cargo_comissionado", "data_exclusao_cargo_comissionado", "cargo_contrato_temporario", "data_exercicio_cargo_contrato_temporario", "data_exclusao_cargo_contrato_temporario"])

    vinculos = vinculos.rename(columns={"letra": "nivel_salarial"})

    logging.info("Extraindo rubricas.")

    # Determinando os nomes das colunas na folha de pagamento
    df_rubricas["nomes_colunas_servidores"] = df_rubricas["tipo"] + df_rubricas["id"] + df_rubricas["nome_abreviado"]
    df_rubricas["nomes_colunas_sem_vinculos"] = df_rubricas["tipo"] + df_rubricas["id"] + " " + df_rubricas["id"] + df_rubricas["nome_abreviado"]

    colunas_servidores = ["mes", "ano", "vinculo"] + df_rubricas["nomes_colunas_servidores"].tolist()
    colunas_sem_vinculo = ["mes", "ano", "cpf"] + df_rubricas["nomes_colunas_sem_vinculos"].tolist()

    # Filtrando as colunas presentes na folha
    colunas_servidores = [coluna for coluna in colunas_servidores if coluna in df_servidores.columns]
    rubricas_servidores = df_servidores[colunas_servidores]

    colunas_sem_vinculo = [coluna for coluna in colunas_sem_vinculo if coluna in df_sem_vinculo.columns]
    rubricas_sem_vinculo = df_sem_vinculo[colunas_sem_vinculo]

    # Transformando colunas em linhas
    rubricas_servidores = rubricas_servidores.melt(id_vars=["mes", "ano", "vinculo"], var_name="rubrica", value_name="valor")
    rubricas_sem_vinculo = rubricas_sem_vinculo.melt(id_vars=["mes", "ano", "cpf"], var_name="rubrica", value_name="valor")

    # Filtrando rubricas zeradas
    rubricas_servidores = rubricas_servidores[rubricas_servidores["valor"] != "0"]
    rubricas_sem_vinculo = rubricas_sem_vinculo[(rubricas_sem_vinculo["valor"] != "0") & (rubricas_sem_vinculo["valor"] != "0,00")]

    # Adicionando o código da rubrica
    rubricas_servidores = rubricas_servidores.merge(df_rubricas[["nomes_colunas_servidores", "id"]], left_on="rubrica", right_on="nomes_colunas_servidores", how="left")
    rubricas_sem_vinculo = rubricas_sem_vinculo.merge(df_rubricas[["nomes_colunas_sem_vinculos", "id"]], left_on="rubrica", right_on="nomes_colunas_sem_vinculos", how="left")
    
    # Remove as colunas desnecessárias
    rubricas_servidores = rubricas_servidores.drop(columns=["nomes_colunas_servidores", "rubrica"]).rename(columns={"id": "rubrica_id"})
    rubricas_sem_vinculo = rubricas_sem_vinculo.drop(columns=["nomes_colunas_sem_vinculos", "rubrica"]).rename(columns={"id": "rubrica_id"})
    
    # Extrai as cargas horárias mensais por referência
    cargas_horarias = df_servidores[["mes", "ano", "vinculo", "ch_mensal", "vencimento", "letra", "cargo_efetivo", "cod_grupo_cargo_efetivo"]].copy()
    cargas_horarias = cargas_horarias[cargas_horarias["cod_grupo_cargo_efetivo"] == "1"]
    cargas_horarias = cargas_horarias.drop(columns=["cod_grupo_cargo_efetivo"])
    
    # Retorna os DataFrames de servidores e vínculos
    return servidores, vinculos, pessoas_sem_vinculo, rubricas_servidores, rubricas_sem_vinculo, cargas_horarias

# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================

def preprocessar_folha() -> dict:
    """
    Função que aplica o serviço de pré-processamento na folha de pagamento.

    Returns:
        dict: Dicionário com a mensagem de conclusão do pré-processamento e a data da última atualização.
    """

    logging.info("Carregando dados.")
    df_servidores = pd.read_csv(PATH_FOLHA, skiprows=1, sep=';', encoding='latin1', dtype='str')
    df_sem_vinculo = pd.read_csv(PATH_FOLHA_SEM_VINCULOS, skiprows=1, sep=';', encoding='latin1', dtype='str')
    df_cargos = pd.read_excel(PATH_CARGOS, dtype='str')
    df_rubricas = pd.read_excel(PATH_RUBRICAS, dtype='str')
    df_unidades = pd.read_excel(PATH_UNIDADES, dtype="str")

    logging.info("Renomeando colunas.")
    df_servidores, df_sem_vinculo = _renomear_colunas(df_servidores, df_sem_vinculo)

    logging.info("Extraindo relatórios.")
    servidores, vinculos, pessoas_sem_vinculo, rubricas_servidores, rubricas_sem_vinculo, cargas_horarias = _extraindo_relatorios(df_servidores, df_sem_vinculo, df_cargos, df_rubricas, df_unidades)

    logging.info("Salvando dados.")
    servidores.to_excel(PATH_SERVIDORES_FOLHA, index=False)
    vinculos.to_excel(PATH_VINCULOS_FOLHA, index=False)
    pessoas_sem_vinculo.to_excel(PATH_CONTRATOS_SEM_VINCULOS_FOLHA, index=False)
    rubricas_servidores.to_excel(PATH_RUBRICAS_SERVIDORES, index=False)
    rubricas_sem_vinculo.to_excel(PATH_RUBRICAS_SEM_VINCULOS, index=False)
    cargas_horarias.to_excel(PATH_CARGAS_HORARIAS_FOLHA, index=False)
    
    logging.info("Pré-processamento concluído.")
    return {"message": "Relatórios extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}