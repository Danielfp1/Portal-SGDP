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

    # Abre o arquivo
    workbook = openpyxl.load_workbook(r"C:\Users\02379883130\Downloads\Pasta1.xlsx", read_only=True)
    worksheet = workbook['Planilha4']

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Obtem o valor das células
        print('Posição - Total - Disciplina - Região')
        for row in worksheet.iter_rows(min_row=2):

            t = Convocacao.query\
                .join(Solicitacao, Convocacao.solicitacao_id == Solicitacao.id)\
                .join(Inscricao, Convocacao.inscricao_id == Inscricao.id)\
                .join(Regiao, Regiao.id == Inscricao.regiao_id)\
                .filter(Solicitacao.disciplina == row[2].value, 
                        Regiao.regiao == row[3].value).all()
            
            posicao = int(row[8].value)
            disciplina = row[2].value
            regiao = row[3].value

            print(f"{posicao} - {len(t)} - {disciplina} - {regiao}")
            if len(t) >= int(posicao):
                print(f"Problema: {posicao} - {len(t)} - {disciplina} - {regiao}")