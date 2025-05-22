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

        # Lê os dados com o Pandas
        df = pd.read_sql("""
                        SELECT 
                            cr.nome,
                            r.regiao,
                            c.data_convocacao,
                            i.cpf,
                            i.nome,
                            i.disciplina,
                            s.status,
                            c.motivo_indeferimento
                        FROM 
                            SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES c
                        INNER JOIN
                            SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS s
                            ON s.id = c.status_id
                        INNER JOIN 
                            SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES i 
                            ON c.inscricao_id = i.id
                        INNER JOIN
                            SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES r 
                            ON i.regiao_id = r.id
                        INNER JOIN
                            SGDP_MUNICIPIOS m
                            ON r.municipio_id = m.id
                        INNER JOIN
                            SGDP_COORDENACOES_REGIONAIS cr
                            ON cr.id = m.coordenacao_regional_id
                        """, db.engine)
        df.to_excel("convocacoes.xlsx", index=False)

        # Verifica o número de solicitações e convocações por coordenação regional
        df_resumo = pd.read_sql("""
                                SELECT
                                    COUNT(s.id) AS num_solicitacoes,
                                    COUNT(c.id) AS num_convocacoes,
                                    cr.nome AS coordenacao_regional
                                FROM
                                    SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES s
                                LEFT JOIN
                                    SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES c
                                    ON s.id = c.solicitacao_id
                                INNER JOIN
                                    SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES r 
                                    ON s.regiao_id = r.id
                                INNER JOIN
                                    SGDP_MUNICIPIOS m
                                    ON r.municipio_id = m.id
                                INNER JOIN
                                    SGDP_COORDENACOES_REGIONAIS cr
                                    ON cr.id = m.coordenacao_regional_id
                                GROUP BY
                                    cr.nome
                                """, db.engine)
        workbook = openpyxl.load_workbook("convocacoes.xlsx")
        worksheet = workbook["Sheet1"]
        worksheet['K1'] = "Coordenacao Regional"
        worksheet['L1'] = "Número de Solicitações"
        worksheet['M1'] = "Número de Convocações"
        for index, row in df_resumo.iterrows():
            worksheet[f'K{index + 2}'] = row["coordenacao_regional"]
            worksheet[f'L{index + 2}'] = row["num_solicitacoes"]
            worksheet[f'M{index + 2}'] = row["num_convocacoes"]
        workbook.save("convocacoes.xlsx")