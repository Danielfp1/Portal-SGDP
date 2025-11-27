# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os processos sem interessados na unidade SEDUC/SUAP-06631."""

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

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados
        df = pd.read_sql("""
            SELECT
                *
            FROM SGDP_PROCESSOS_SEI
            WHERE unidade = 'SEDUC/SUAP-06631'
            AND data = CAST(GETDATE() AS DATE)
            AND interessados = ' '
            """, db.engine, dtype="str")

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)