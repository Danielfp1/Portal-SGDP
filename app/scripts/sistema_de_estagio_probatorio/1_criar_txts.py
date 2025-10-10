# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
import subprocess
import requests
from io import StringIO
import shutil
import time
from datetime import datetime
import pandas as pd
import pyodbc
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from dotenv import load_dotenv

# Imports locais
from app.config.config import create_context
from app.utils.encode_utils import decode

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\Sistema de Estágio Probatório\Professores Probatório.xlsx"
    planilha = "ARQUIVO TXT"
    col_vinculo_excel = 1
    col_cpf_coordenador_excel = 2
    col_cpf_gestor_1_excel = 3
    col_cpf_gestor_2_excel = 4
    col_cpf_gestor_3_excel = 5

    col_vinculo_pandas = col_vinculo_excel - 1
    col_cpf_coordenador_pandas = col_cpf_coordenador_excel - 1
    col_cpf_gestor_1_pandas = col_cpf_gestor_1_excel - 1
    col_cpf_gestor_2_pandas = col_cpf_gestor_2_excel - 1
    col_cpf_gestor_3_pandas = col_cpf_gestor_3_excel - 1

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Conexão com o banco de dados
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\Enzo\Leya\Estágio Probatório\Probatório 10-2025.accdb"
    conn = pyodbc.connect(connection_string)
    df = pd.read_sql("SELECT * FROM tb", con=conn)

    # Remove os caracteres especiais de CPF e substitui nan por string vazia
    df.iloc[:, col_cpf_coordenador_pandas] = df.iloc[:, col_cpf_coordenador_pandas].astype(str).str.replace('.', '').str.replace('-', '').str.strip()
    df.iloc[:, col_cpf_gestor_1_pandas] = df.iloc[:, col_cpf_gestor_1_pandas].astype(str).str.replace('.', '').str.replace('-', '').str.strip()
    df.iloc[:, col_cpf_gestor_2_pandas] = df.iloc[:, col_cpf_gestor_2_pandas].astype(str).str.replace('.', '').str.replace('-', '').str.strip()
    df.iloc[:, col_cpf_gestor_3_pandas] = df.iloc[:, col_cpf_gestor_3_pandas].astype(str).str.replace('.', '').str.replace('-', '').str.strip()
    df = df.replace('None', '')

    # Cria um arquivo csv para cada linha
    if not os.path.exists("tmp/Sistema de Estágio Probatório"):
        os.makedirs("tmp/Sistema de Estágio Probatório")

    for index, row in df.iterrows():

        with open(f"tmp/Sistema de Estágio Probatório/{row.vinculo}.txt", "w") as f:
            f.write(f"{row.vinculo};{row.cpf_coordenador};{row.cpf_gestor_1};{row.cpf_gestor_2};{row.cpf_gestor_3}")