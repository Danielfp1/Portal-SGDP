# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func, text
import pandas as pd
import xlwings as xw
import numpy as np
from sqlalchemy import or_
import pyodbc

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade

from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha
        wb = xw.Book(r"C:\Users\02379883130\Downloads\todos.xlsx")
        sheet = wb.sheets['Planilha1'] 

        # Itera sobre as linhas
        i = 1
        while True:
            i += 1

            # Sai após o último CPF
            if not sheet.range(f'A{i}').value:
                break

            # Ignora linhas já preenchidas
            if sheet.range(f'O{i}').value:
                continue

            funcoes = db.session.execute(text(f"""
                SELECT DISTINCT
                    STRING_AGG(CAST(f.descricao AS VARCHAR(MAX)), ', ') WITHIN GROUP (ORDER BY f.descricao) AS funcoes
                FROM SGDP_MODULACOES m
                JOIN SGDP_VINCULOS v ON v.id = m.vinculo_id
                JOIN SGDP_FUNCOES f ON f.id = m.funcao_id
                WHERE 
                    v.vinculo = {sheet.range(f'C{i}').value}
                    AND m.data_retirada IS NULL
                GROUP BY m.vinculo_id
            """)).fetchone()

            sheet.range(f'O{i}').value = funcoes