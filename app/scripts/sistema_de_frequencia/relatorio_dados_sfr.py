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

        # Busca os dados do SFR dos servidores filtrados
        df = pd.read_sql(f"""
            SELECT
            s.cpf,
            s.nome AS nome_servidor,
            CONCAT(f.id, f.descricao) AS funcao,
            sfr.*
            FROM SGDP_SISTEMA_FREQUENCIA_DADOS_SERVIDOR sfr
            INNER JOIN SGDP_SERVIDORES s ON s.id = sfr.servidor_id
            INNER JOIN SGDP_VINCULOS_ATIVOS v ON v.servidor_id = s.id
            LEFT JOIN SGDP_MODULACOES_ATIVAS m ON m.vinculo_id = v.id
            INNER JOIN SGDP_FUNCOES f ON f.id = m.funcao_id
            INNER JOIN SGDP_UNIDADES u ON u.id = m.unidade_id
            WHERE u.nome_folha LIKE '%GUSTAV RITTER%'
                """, db.engine)
        
        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)