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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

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

        # Utiliza data da transação das férias - estatutário como referência para data de fechamento da folha
        mes_de_cobranca = 8
        data_fechamento_folha = '2025-08-21'
        primeiro_dia_do_mes = '2025-08-01'
        ultimo_dia_do_mes = '2025-08-31'
        df = pd.read_sql(f"""
            SELECT
                v.vinculo,
                s.cpf,
                s.nome,
                o.tipo_de_ocorrencia,
                o.data_de_inicio,
                o.data_de_termino,
                o.data_da_transacao,
                o.data_de_invalidacao
            FROM SGDP_OCORRENCIAS o
            INNER JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
            INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
            WHERE o.grupo_de_ocorrencia = 'Afastamento'
            AND o.data_da_transacao > '{data_fechamento_folha}'
            AND (o.data_de_inicio <= '{ultimo_dia_do_mes}' AND o.data_de_termino >= '{primeiro_dia_do_mes}')
                        """, db.engine)
        
        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)