# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para mudar o status da convocação para licença médica, paternidade ou maternidade de modo que o servidor retorne ao banco de habilitados."""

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
        inscricao = Inscricao.query.filter(Inscricao.inscricao == 94704).first()

        # Verifica se já foi feita uma nova convocação na mesma convocação
        convocacao = inscricao.convocacoes[-1]
        convocacao.status_id = 6 # Licença médica, paternidade ou maternidade
        convocacao.motivo_indeferimento = "Servidor afastado por licença médica, paternidade ou maternidade."
        convocacao.data_fim_impedimento = datetime.strptime("26/07/2025", "%d/%m/%Y").date()
        db.session.commit()
        logging.info(f"Status da convocação atualizada.")