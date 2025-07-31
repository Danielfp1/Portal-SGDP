# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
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

        # Procura a inscrição
        inscricao = Inscricao.query.filter(Inscricao.inscricao == 94297).first()

        # Verifica se já foi feita uma nova convocação na mesma convocação
        convocacao = inscricao.convocacoes[-1]
        convocacoes = convocacao.solicitacao.convocacoes
        if convocacoes[-1].inscricao.inscricao != inscricao.inscricao:
            logging.info(f"Já foi feita uma nova convocação na mesma solicitação: Solicitação de id nº {convocacoes[-1].solicitacao.id} - Inscrição nº {convocacoes[-1].inscricao.inscricao} - Convocação de id nº {convocacoes[-1].id}.")
            sys.exit(0)
        
        # Reverte a convocação
        convocacao.status_id = 1
        convocacao.solicitacao.status_id = 3
        convocacao.motivo_indeferimento = None
        db.session.commit()
        logging.info(f"Status da convocação revertida com sucesso para a inscrição {inscricao.inscricao}.")