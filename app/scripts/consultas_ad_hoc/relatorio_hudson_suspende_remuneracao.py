# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar as ocorrências de suspende remuneração."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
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
        df = pd.read_sql("""
                        SELECT
                            v.vinculo,
                            s.cpf,
                            o.*
                        FROM SGDP_OCORRENCIAS o
                        JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
                        JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                        WHERE o.tipo_de_ocorrencia = 'Suspende Remuneração' AND o.data_de_termino > GETDATE() AND o.data_de_invalidacao IS NULL
                        """, db.engine, dtype="str")
        
        df.to_excel("relatorio.xlsx", index=False)