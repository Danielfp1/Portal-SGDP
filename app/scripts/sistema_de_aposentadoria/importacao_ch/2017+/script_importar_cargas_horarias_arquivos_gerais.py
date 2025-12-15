# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar vínculos ainda não encontrados na nossa base de dados."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.formatacoes_utils import formatar_cpf
from app.models.base.Vinculo import Vinculo
from app.models.base.Unidade import Unidade
from app.models.base.Servidor import Servidor
from app.models.base.Cargo import Cargo
from app.models.base.Referencia import Referencia
from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def formatar_arquivo(filepath):
    """Formata o arquivo csv para garantir que todas as colunas estejam no formato correto."""

    # Lê a planilha
    df = pd.read_csv(filepath, skiprows=1, sep=';', encoding='latin1', dtype="str")

    # Renomeia as colunas
    df = df.rename(columns={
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
        "R100046VENCIMENTO EFETIVO": "vencimento",
        "COD GRUPO CARGO EFETIVO": "cod_grupo_cargo_efetivo",
    })

    # Substitui os valores nulos por None
    df = df.replace({pd.NA: None, '': None, "-": None})
    
    # Converte as datas para o formato correto
    df['referencia'] = df['referencia'].apply(lambda x: x.zfill(6) if x else x)
    df['data_nascimento'] = df['data_nascimento'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exercicio_cargo_efetivo'] = df['data_exercicio_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exclusao_cargo_efetivo'] = df['data_exclusao_cargo_efetivo'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exercicio_cargo_comissionado'] = df['data_exercicio_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exclusao_cargo_comissionado'] = df['data_exclusao_cargo_comissionado'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exercicio_cargo_contrato_temporario'] = df['data_exercicio_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)
    df['data_exclusao_cargo_contrato_temporario'] = df['data_exclusao_cargo_contrato_temporario'].apply(lambda x: datetime.strptime(x, '%d/%m/%Y').strftime('%Y-%m-%d') if x else None)

    # Extraindo dados dos servidores
    df = df[["referencia", "ch_mensal", "cod_grupo_cargo_efetivo", "vencimento", "letra", "vinculo", "cpf", "nome",  "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep", "situacao_vinculo", "cargo_efetivo", "data_exercicio_cargo_efetivo", "data_exclusao_cargo_efetivo", "cargo_comissionado", "data_exercicio_cargo_comissionado", "data_exclusao_cargo_comissionado", "cargo_contrato_temporario", "data_exercicio_cargo_contrato_temporario", "data_exclusao_cargo_contrato_temporario", "unidade", "municipio_unidade"]].copy()
    
    # Filtra apenas os professores
    df = df[df["cod_grupo_cargo_efetivo"] == "1"]
    
    # Formata o vencimento
    df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')
    
    # Cria colunas para consolidar os dados de diferentes tipos de vínculos (efetivos, comissionados e contratos)
    df['data_inicio'] = None
    df['data_fim'] = None
    df['cargo'] = None

    # Itera sobre o DataFrame para organizar os cargos efetivos, comissionados e contratos temporários
    for index, row in df.iterrows():

        # Verifica se o servidor possui cargo efetivo
        if row['cargo_efetivo']:
            df.loc[index, 'data_inicio'] = row['data_exercicio_cargo_efetivo']
            df.loc[index, 'data_fim'] = row['data_exclusao_cargo_efetivo']
            df.loc[index, 'cargo'] = row['cargo_efetivo']

        # Verifica se o servidor possui cargo comissionado
        elif row['cargo_comissionado']:
            df.loc[index, 'data_inicio'] = row['data_exercicio_cargo_comissionado']
            df.loc[index, 'data_fim'] = row['data_exclusao_cargo_comissionado']
            df.loc[index, 'cargo'] = row['cargo_comissionado']

        # Verifica se o servidor possui contrato temporário
        elif row['cargo_contrato_temporario']:
            df.loc[index, 'data_inicio'] = row['data_exercicio_cargo_contrato_temporario']
            df.loc[index, 'data_fim'] = row['data_exclusao_cargo_contrato_temporario']
            df.loc[index, 'cargo'] = row['cargo_contrato_temporario']

    # Traduz nome dos cargos alterados
    df['cargo'] = df['cargo'].str.replace("SEDUCE", "SEDUC")
    df['cargo'] = df['cargo'].replace({"C.Temporário - Apoio Administrativo - Nível Elementar - SEDUC": "C.Temporário - Apoio Administrativo - Nível Fundamental - SEDUC",
        "C.Temporário - Advogado - SEDUC": "C.Temporário - Direito - SEDUC",
        "C.Temporário - Engenheiro de Computação - SEDUC": "C.Temporário - Engenheiro da Computação - SEDUC",
        "C.Temporário - Músico I/SPALLA - SEDUC": "C.Temporário - Músico I/SPALLA - SECULT",
        "C.Temporário - Músico II/NAIPE - SEDUC": "C.Temporário - Músico II/NAIPE - SECULT",
        "C.Temporário - Músico III/SESSÃO - SEDUC": "C.Temporário - Músico III/SESSÃO - SECULT",
        "Analista de Transportes e Obras-QT-PCR-CLT-RPPS-18.276": "Analista de Transportes e Obras-QT-PCR-CLT-RPPS - 18.276",
        "Assistente Legislativo - AL": "Assistente Legislativo - ASSEMBLÉIA LEGISLATIVA",
        "Auditor de Controle Interno - DF": "Auditor de Controle Interno - GDF",
        })

    return df


if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        filepaths = [
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122025.txt",
            r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012025.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012024.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012023.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012022.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012021.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012020.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012019.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012018.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_122017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_112017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_102017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_092017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_082017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_072017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_062017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_052017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_042017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_032017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_022017.txt",
            # r"Z:\SUPGDP\SISTEMA_SGDP\Base\Diario\Arquivo_Completo\ARQUIVO_COMPLETO_309_012017.txt"
        ]
        
        for filepath in filepaths:

            # Lê a planilha
            logging.info(f"Lendo arquivo: {filepath}.")
            df = formatar_arquivo(filepath)

            # Busca a referência na base de dados
            referencia = df.iloc[0].referencia
            ano = int(referencia[2:])
            mes = int(referencia[:2])
            referencia_db = Referencia.query.filter(Referencia.mes == mes, Referencia.ano == ano).first()
            if not referencia_db:
                referencia_db = Referencia(mes=mes, ano=ano, comparativos_de_diferencas ='15', comparativos='15', bloqueios='15', entrega_tesouro='15', fechamento_real=f'{ano}-{mes:02d}-15', fechamento_frequencia=f'{ano}-{mes:02d}-05')
                db.session.add(referencia_db)
                db.session.commit()
                logging.info(f"Referência {referencia_db.mes}/{referencia_db.ano} criada na base de dados.")

            # Itera sobre as linhas da planilha
            for i in df.index:

                try:
                    
                    # Pega os dados da linha
                    vinculo = df.at[i, 'vinculo']
                    cargo = df.at[i, 'cargo']
                    ch = df.at[i, 'ch_mensal']
                    cpf = formatar_cpf(df.at[i, 'cpf'])
                    nome = df.at[i, 'nome']
                    data_nascimento = df.at[i, 'data_nascimento']
                    sexo = df.at[i, 'sexo']
                    rg = df.at[i, 'rg']
                    nome_mae = df.at[i, 'nome_mae']
                    escolaridade = df.at[i, 'escolaridade']
                    situacao_vinculo = df.at[i, 'situacao_vinculo']
                    data_inicio = df.at[i, 'data_inicio']
                    data_fim = df.at[i, 'data_fim']
                    letra = df.at[i, 'letra']
                    vencimento = df.at[i, 'vencimento']
                    
                    # Ignora cargos de ACERTO
                    if "ACERTO" in cargo.upper() or "84" in cargo:
                        continue
                    
                    # Busca o cargo
                    cargo_db = Cargo.query.filter(Cargo.descricao == cargo).first()
                    if not cargo_db:
                        raise Exception(f"Cargo {cargo} não encontrado na base de dados.")
                    
                    # Busca o servidor na base de dados
                    servidor_db = Servidor.query.filter(Servidor.cpf == cpf).first()
                    if not servidor_db:
                        servidor_db = Servidor(cpf=cpf, nome=nome, data_nascimento=data_nascimento, sexo=sexo, rg=rg, nome_mae=nome_mae, escolaridade=escolaridade)
                        db.session.add(servidor_db)
                        db.session.commit()
                        logging.info(f"Servidor {cpf} - {nome} criado na base de dados.")
                        
                    # Busca o vínculo na base de dados
                    vinculo_db = Vinculo.query.filter(Vinculo.vinculo == vinculo).first()
                    if not vinculo_db:
                        vinculo_db = Vinculo(vinculo=vinculo, servidor_id=servidor_db.id, cargo_id=cargo_db.id, situacao_vinculo=situacao_vinculo, data_inicio=data_inicio, data_fim=data_fim, fora_da_folha_pagamento=True)
                        db.session.add(vinculo_db)
                        db.session.commit()
                        logging.info(f"Vínculo {vinculo} criado na base de dados.")
                    
                    # Cria o registro de carga horária, se não existir
                    ch_db = CargaHorariaReferencia.query.filter(CargaHorariaReferencia.vinculo_id == vinculo_db.id, CargaHorariaReferencia.referencia_id == referencia_db.id).first()
                    if not ch_db:
                        ch_db = CargaHorariaReferencia(vinculo_id=vinculo_db.id, 
                                                       referencia_id=referencia_db.id, 
                                                       ch=ch,
                                                       letra=letra,
                                                       vencimento=vencimento,
                                                       cargo_id=cargo_db.id)
                        db.session.add(ch_db)
                        db.session.commit()
                        logging.info(f"Carga horária do vínculo {vinculo} para a referência {referencia_db.mes}/{referencia_db.ano} criada na base de dados.")

                except Exception as e:

                    # Envia os erros para um arquivo
                    logging.error(f"Erro ao importar vínculo {vinculo} do arquivo {filepath}: {e}")
                    db.session.rollback()
                    with open(r"erros_importacao_vinculos.csv", "a") as f:
                        f.write(f"{filepath};{cpf};{vinculo};{cargo};{ch};{e}\n")
                    continue
