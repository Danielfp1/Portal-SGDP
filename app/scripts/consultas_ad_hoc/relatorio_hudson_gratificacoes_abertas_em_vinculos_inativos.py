# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar gratificações abertas em vínculos inativos."""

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
                s.cpf,
                s.nome,
                v.vinculo,
                c.descricao AS cargo,
                cg.descricao AS grupo_de_cargo,
                v.data_inicio AS data_de_inicio_do_vinculo,
                v.data_fim AS data_de_fim_do_vinculo,
                o.identificador,
                o.tipo_de_ocorrencia,
                o.grupo_de_ocorrencia,
                o.data_da_transacao,
                o.data_de_inicio,
                o.data_de_termino,
                o.data_de_invalidacao,
                o.dados_da_invalidacao
            FROM SGDP_SERVIDORES s
            JOIN SGDP_VINCULOS v ON s.id = v.servidor_id
            JOIN SGDP_CARGOS c ON c.id = v.cargo_id
            JOIN SGDP_CARGOS_GRUPOS cg ON cg.id = c.cargos_grupos_id
            JOIN SGDP_OCORRENCIAS o ON o.vinculo_id = v.id
            WHERE
                v.data_fim < GETDATE()
                AND c.descricao NOT LIKE '%ACERTO%'
                AND o.data_de_invalidacao IS NULL
                AND o.data_de_termino IS NULL
                AND (o.tipo_de_ocorrencia LIKE '%Gratificação%'
                    OR o.tipo_de_ocorrencia LIKE 'Função Comissionada%')""", db.engine)

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)