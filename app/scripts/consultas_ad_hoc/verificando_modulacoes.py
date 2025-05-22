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
# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\Bloqueio_abertos_10.04.2025 (2).xlsx"
    planilha = "Planilha1"

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Carrega a planilha
        df = pd.read_excel(arquivo, sheet_name=planilha)

        # Adiciona coluna de carga horária de acordo com a modulação do vínculo
        for index, row in df.iterrows():
            
            # Busca o vínculo pelo número de vínculo
            vinculo = Vinculo.query.filter(Vinculo.vinculo == row["VINCULO"]).first()

            # Soma a carga horária das modulações ativas do vínculo
            modulacoes_ativas = Modulacao.query\
                    .join(Vinculo, Modulacao.vinculo_id == Vinculo.id)\
                    .filter(Vinculo.vinculo == row["VINCULO"])\
                    .filter(
                        or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= datetime.now()),
                        or_(Modulacao.data_retirada.is_(None), Modulacao.data_retirada >= datetime.now()))\
                    .all()
            
            carga_horaria = 0
            for modulacao in modulacoes_ativas:
                carga_horaria += modulacao.carga_horaria

            # Adiciona a carga horária à coluna
            df.loc[index, "STATUS_BASE"] = "MODULADO" if modulacoes_ativas else "NÃO MODULADO"
            df.loc[index, "CH_BASE"] = carga_horaria

        # Exporta a planilha com as colunas atualizadas
        df.to_excel(f'ch.xlsx', sheet_name=planilha, index=False)
                
                
