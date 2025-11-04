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

        # Lê os dados da planilha
        df_excel = pd.read_excel(r"C:\Users\02379883130\Downloads\Folga de 3 (três) dias(1-1747).xlsx", sheet_name="Sheet1")
        df_excel['cpf'] = df_excel.apply(lambda row: formatar_cpf(row['Informe os números do seu CPF (ex: 00000000000).']), axis=1)

        # Lê os dados dos servidores lotados na centralizada
        df_centralizada = pd.read_sql("""
                        SELECT
                            servidor.cpf,
                            servidor.nome,
                            unidade.nome_folha AS unidade_rhnet,
                            coordenacao_regional.nome
                        FROM SGDP_SERVIDORES servidor
                        JOIN SGDP_VINCULOS vinculo ON servidor.id = vinculo.servidor_id
                        JOIN SGDP_UNIDADES unidade ON vinculo.unidade_id = unidade.id
                        JOIN SGDP_COORDENACOES_REGIONAIS coordenacao_regional ON coordenacao_regional.id = unidade.coordenacao_regional_id
                        WHERE
                                coordenacao_regional.nome = 'CENTRALIZADA'
                            AND
                                vinculo.vinculo IS NOT NULL 
                            AND 
                                (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
                        """, db.engine, dtype="str")
        
        # Verifica quem não respondeu
        nao_responderam = df_centralizada[~df_centralizada['cpf'].isin(df_excel['cpf'])]

        # Exporta para Excel
        nao_responderam.to_excel("relatorio.xlsx", index=False)