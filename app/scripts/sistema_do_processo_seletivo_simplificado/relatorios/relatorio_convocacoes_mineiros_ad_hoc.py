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
from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Busca as convocações de Mineiros
        query = Convocacao.query\
            .join(Inscricao, Convocacao.inscricao_id == Inscricao.id)\
            .join(Regiao, Inscricao.regiao_id == Regiao.id)\
            .join(Municipio, Regiao.municipio_id == Municipio.id)\
            .join(CoordenacaoRegional, Municipio.coordenacao_regional_id == CoordenacaoRegional.id)\
            .filter(CoordenacaoRegional.nome == "CRE-MINEIROS")
        
        # Exporta para o Excel
        df = pd.read_sql(query.statement, db.engine, dtype="str")
        df.to_excel("convocacoes_mineiros.xlsx", index=False)

