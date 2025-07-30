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

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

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
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha
        wb = xw.Book(r"C:\Users\02379883130\Downloads\rescindidos_julho_2025.xlsx")
        sheet = wb.sheets['Consulta8'] 

        # Itera sobre as linhas
        i = 1
        while True:
            i += 1

            print(f"Linha {i}: {sheet.range(f'A{i}').value}")

            # Sai após o último CPF
            if not sheet.range(f'A{i}').value:
                break

            # Ignora linhas já preenchidas
            if sheet.range(f'E{i}').value:
                continue

            # Busca as informações do PSS
            inscricao = Inscricao.query.filter(Inscricao.cpf == formatar_cpf(sheet.range(f'A{i}').value)).first()
            if inscricao:
                sheet.range(f'L{i}').value = inscricao.inscricao
                convocacoes = inscricao.convocacoes
                if convocacoes:
                    status_ultima_convocacao = convocacoes[-1].status.status
                    sheet.range(f'M{i}').value = status_ultima_convocacao