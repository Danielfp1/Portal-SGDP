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
from sqlalchemy import func, or_
import pandas as pd
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.selenium_utils import iniciar_firefox
from app.utils.rhnet_utils import acessar_rhnet, consulta_servidor_pensionista_previdenciario
from app.utils.expresso_utils import realizar_login


# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha do Excel
        wb = openpyxl.load_workbook(r"C:\Users\02379883130\Downloads\modelo_importacao_colaboradores preenchido.xlsx", data_only=True)
        ws = wb["Planilha1"]

        # Preenche a coluna de estado civil
        driver = iniciar_firefox()
        realizar_login(driver)
        acessar_rhnet(driver)
        for row in ws.iter_rows(min_row=2):

            # Pula os valores já preenchidos
            if row[5].value:
                continue

            # Busca o CPF
            cpf = row[2].value

            # Busca o estado civil no RHNet
            estado_civil = None
            while estado_civil is None:
                try:
                    estado_civil = consulta_servidor_pensionista_previdenciario(driver, cpf).get("estado_civil")
                except:
                    pass

            # Preenche a planilha
            row[5].value = estado_civil

        # Salva o arquivo atualizado
        wb.save(r"C:\Users\02379883130\Downloads\modelo_importacao_colaboradores preenchido com estado civil.xlsx")