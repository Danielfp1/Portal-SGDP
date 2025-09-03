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
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Query para buscar os dados das entrevistas
        df = pd.read_sql("""
            WITH ultima_convocacao AS (
                SELECT
                    convocacao.*,
                    ROW_NUMBER() OVER (
                        PARTITION BY convocacao.solicitacao_id 
                        ORDER BY convocacao.data_convocacao DESC
                    ) AS rn
                FROM SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES convocacao)
            SELECT
                cre.nome,
                regiao.regiao,
                ultima_convocacao.entrevistador,
                ultima_convocacao.data_entrevista,
                ultima_convocacao.horario_entrevista,
                inscricao.inscricao,
                inscricao.nome
            FROM SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES solicitacao
            INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES regiao
                ON solicitacao.regiao_id = regiao.id
            INNER JOIN SGDP_MUNICIPIOS municipio
                ON regiao.municipio_id = municipio.id
            INNER JOIN SGDP_COORDENACOES_REGIONAIS cre
                ON cre.id = municipio.coordenacao_regional_id
            INNER JOIN ultima_convocacao
                ON ultima_convocacao.solicitacao_id = solicitacao.id
                AND ultima_convocacao.rn = 1
            INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES inscricao 
                ON ultima_convocacao.inscricao_id = inscricao.id
            WHERE solicitacao.status_id = 3
        """, db.engine)

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)