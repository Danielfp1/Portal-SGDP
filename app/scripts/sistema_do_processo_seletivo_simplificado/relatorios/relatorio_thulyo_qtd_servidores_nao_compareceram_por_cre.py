# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para gerar um relatório da quantidade de servidores que não compareceram por CRE no processo seletivo simplificado."""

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

        # Lê os dados com o Pandas
        df_quantitativos = pd.read_sql("""
                        SELECT
                            regiao.regiao,
                            SUM(CASE WHEN convocacao.motivo_indeferimento = 'Não Compareceu' THEN 1 ELSE 0 END) AS nao_compareceram,
                            SUM(CASE WHEN inscricao.situacao = 'Habilitado(a)' THEN 1 ELSE 0 END) AS quantidade_convocados
                        FROM SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES convocacao
                        INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES inscricao ON convocacao.inscricao_id = inscricao.id
                        INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES regiao ON inscricao.regiao_id = regiao.id
                        GROUP BY
                            regiao.regiao
                        """, db.engine, dtype="str")
        
        # Lê os dados com o Pandas
        df_nao_compareceram = pd.read_sql("""
                        SELECT
                            inscricao.disciplina,
                            regiao.regiao,
                            inscricao.inscricao,
                            inscricao.nome,
                            inscricao.email,
                            inscricao.telefone_residencial,
                            inscricao.telefone_celular,
                            convocacao.motivo_indeferimento
                        FROM SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES convocacao
                        INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES inscricao ON convocacao.inscricao_id = inscricao.id
                        INNER JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES regiao ON inscricao.regiao_id = regiao.id
                        WHERE
                            inscricao.situacao = 'Habilitado(a)'
                            AND convocacao.motivo_indeferimento = 'Não Compareceu'
                        """, db.engine, dtype="str")

        # Exporta os dados para um arquivo Excel
        df_quantitativos.to_excel("quantitativos_servidores_nao_compareceram_por_regiao.xlsx", index=False)
        df_nao_compareceram.to_excel("servidores_que_nao_compareceram.xlsx", index=False)