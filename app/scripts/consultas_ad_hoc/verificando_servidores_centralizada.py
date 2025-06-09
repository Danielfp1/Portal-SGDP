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

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Busca a qtd de servidores modulados na centralizada
        servidores = Servidor.query\
                        .join(Vinculo, Servidor.id == Vinculo.servidor_id)\
                        .join(Modulacao, Vinculo.id == Modulacao.vinculo_id)\
                        .join(Unidade, Modulacao.unidade_id == Unidade.id)\
                        .join(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)\
                        .filter(Unidade.coordenacao_regional_id == 1, 
                            or_(Modulacao.data_retirada.is_(None), Modulacao.data_retirada >= datetime.now()))\
                        .all()
                
        pass
