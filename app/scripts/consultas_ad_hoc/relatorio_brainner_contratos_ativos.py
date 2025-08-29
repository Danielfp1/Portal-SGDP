# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os atestados dos servidores modulados em Morrinhos."""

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

        # Lê os dados dos servidores lotados na centralizada
        df = pd.read_sql("""
            SELECT
                v.vinculo,
                s.cpf,
                s.nome,
                c.descricao,
                cr.nome
            FROM SGDP_SERVIDORES s
            JOIN SGDP_VINCULOS v ON s.id = v.servidor_id
            JOIN SGDP_CARGOS c ON c.id = v.cargo_id
            JOIN SGDP_CARGOS_GRUPOS cg ON cg.id = c.cargos_grupos_id
            JOIN SGDP_UNIDADES u ON u.id = v.unidade_id
            JOIN SGDP_COORDENACOES_REGIONAIS cr ON cr.id = u.coordenacao_regional_id
            WHERE 
                cg.tipo = 'Contrato Temporario'
                AND
                (v.data_fim IS NULL OR v.data_fim > GETDATE())
                AND
                c.descricao NOT LIKE '%ACERTO%'
                         
                        """, db.engine, dtype="str")

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)