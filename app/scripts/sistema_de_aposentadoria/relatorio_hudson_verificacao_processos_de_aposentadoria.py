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
from sqlalchemy import func
import pandas as pd
import xlwings as xw
import numpy as np
from sqlalchemy import or_

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.ProcessosSEI import ProcessosSEI

from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha
        wb = xw.Book(r"C:\Users\02379883130\Downloads\ADM_SEDUC ate 31.03.1990.xlsx")
        sheet = wb.sheets['Planilha1'] 

        # Itera sobre as linhas
        i = 3
        while True:
            i += 1

            # Sai após o último CPF
            if not sheet.range(f'B{i}').value:
                break

            # Ignora linhas já preenchidas
            if sheet.range(f'O{i}').value:
                continue

            # Busca o processo
            servidor = Servidor.query.filter(Servidor.cpf == sheet.range(f"E{i}").value).first()
            if servidor:
                processo_suap = ProcessosSEI.query.filter(ProcessosSEI.interessados.ilike(f"%{servidor.nome}%"), ProcessosSEI.unidade == 'SEDUC/SUAP-06631').first()
                processo_supace = ProcessosSEI.query.filter(ProcessosSEI.interessados.ilike(f"%{servidor.nome}%"), ProcessosSEI.unidade == 'SEDUC/SUPACE-12483').first()
            else:
                processo_suap = ProcessosSEI.query.filter(ProcessosSEI.interessados.ilike(f"%{sheet.range(f"C{i}").value}%"), ProcessosSEI.unidade == 'SEDUC/SUAP-06631').first()
                processo_supace = ProcessosSEI.query.filter(ProcessosSEI.interessados.ilike(f"%{sheet.range(f"C{i}").value}%"), ProcessosSEI.unidade == 'SEDUC/SUPACE-12483').first()
                
            sheet.range(f'N{i}').value = processo_suap.processo if processo_suap else "-"
            sheet.range(f'O{i}').value = processo_supace.processo if processo_supace else "-"