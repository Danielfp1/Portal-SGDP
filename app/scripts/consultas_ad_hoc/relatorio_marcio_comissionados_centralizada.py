# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os servidores comissionados da CENTRALIZADA para o Márcio."""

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
                servidor.cpf,
                servidor.nome,
                unidade.nome_analitico AS unidade,
                cargo.descricao AS cargo,
                vinculo.vinculo,
                vinculo.data_inicio,
                vinculo.data_fim,
                         
                -- Evitar filtrar as linhas com pagamento bloqueado
                (SELECT
                    rubrica_vinculo.valor
                    FROM SGDP_RUBRICAS_VINCULOS rubrica_vinculo 
                    JOIN SGDP_RUBRICAS rubrica ON rubrica.id = rubrica_vinculo.rubrica_id
                    JOIN SGDP_REFERENCIAS referencia ON referencia.id = rubrica_vinculo.referencia_id
                    WHERE
                        vinculo.id = rubrica_vinculo.vinculo_id
                        AND rubrica.nome_abreviado = 'SUBSIDIO CARGO COMISSAO'
                        AND referencia.ano = 2025 AND referencia.mes = 7) AS SUBSIDIO_CARGO_COMISSAO
                         
            FROM SGDP_VINCULOS vinculo
            LEFT JOIN SGDP_SERVIDORES servidor ON servidor.id = vinculo.servidor_id
            LEFT JOIN SGDP_UNIDADES unidade ON vinculo.unidade_id = unidade.id
            LEFT JOIN SGDP_COORDENACOES_REGIONAIS coordenacao_regional ON coordenacao_regional.id = unidade.coordenacao_regional_id
            LEFT JOIN SGDP_CARGOS cargo ON vinculo.cargo_id = cargo.id
            WHERE
                coordenacao_regional.nome = 'CENTRALIZADA'
                AND cargo.descricao IN ('Assessor A1', 'Assessor A2', 'Assessor A3', 'Assessor A4', 'Assessor A5', 'Assessor A6', 'Assessor A7', 'Assessor A8', 'Assessor A9')
                        """, db.engine)

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)