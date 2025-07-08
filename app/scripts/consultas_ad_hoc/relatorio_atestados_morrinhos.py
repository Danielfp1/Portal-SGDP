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
                coordenacao_regional.nome AS coordenacao_regional,
                unidade.mdl,
                unidade.caracteristica,
                unidade.nome_analitico AS unidade,
                servidor.cpf,
                servidor.nome,
                ocorrencia.tipo_de_ocorrencia,
                ocorrencia.grupo_de_ocorrencia,
                FORMAT(ocorrencia.data_de_inicio, 'dd/MM/yyyy') AS data_de_inicio,
                FORMAT(ocorrencia.data_de_termino, 'dd/MM/yyyy') AS data_de_termino
            FROM SGDP_SERVIDORES servidor
            JOIN SGDP_VINCULOS vinculo ON servidor.id = vinculo.servidor_id
            JOIN SGDP_UNIDADES unidade ON vinculo.unidade_id = unidade.id
            JOIN SGDP_COORDENACOES_REGIONAIS coordenacao_regional ON coordenacao_regional.id = unidade.coordenacao_regional_id
            JOIN SGDP_OCORRENCIAS ocorrencia ON ocorrencia.vinculo_id = vinculo.id
            WHERE
                    unidade.caracteristica LIKE '%integral%'
                AND
                    coordenacao_regional.nome = 'CRE-MORRINHOS'
                AND
                    vinculo.vinculo IS NOT NULL 
                AND 
                    (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
                AND
                    (ocorrencia.data_de_inicio >= '2025-01-01')
                AND
                    (ocorrencia.grupo_de_ocorrencia = 'Frequencia' OR ocorrencia.grupo_de_ocorrencia = 'Afastamento')
                        """, db.engine, dtype="str")

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)