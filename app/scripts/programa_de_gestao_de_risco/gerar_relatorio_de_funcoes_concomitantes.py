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
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê pivoteados das modulações pivoteados por função de um mesmo vínculo. Ex.: vinculo_id = 1, funcao_id_1 = 1, funcao_id_2 = 2, ...
        df = pd.read_sql("""
            SELECT DISTINCT
                STRING_AGG(CAST(m.funcao_id AS VARCHAR(MAX)), ', ') WITHIN GROUP (ORDER BY m.funcao_id) AS funcoes
            FROM SGDP_MODULACOES m
            WHERE 
                m.vinculo_id IS NOT NULL
                AND m.data_retirada IS NULL
            GROUP BY m.vinculo_id
        """, db.engine, dtype="str")

        # Separa as funções em colunas
        df = df['funcoes'].str.split(', ', expand=True)

        # Verifica se há funções iguais em colunas diferentes. Exemplo: ['1', '1', '1'] e ['1', '1', '1'] devem ser consideradas iguais
        df = df.apply(lambda x: pd.Series(sorted(x.dropna())), axis=1)

        # Verifica se as mesmas funções estão em ordens diferentes em linhas diferentes. Exemplo: ['1', '2'] e ['2', '1'] devem ser consideradas iguais
        df['par'] = df.apply(lambda row: frozenset([row[0], row[1], row[2], row[3]]), axis=1)
        df = df.drop_duplicates(subset='par')
        df = df.drop(columns=['par'])

        # Renomeia as colunas
        df.columns = [f'funcao_{i+1}' for i in range(df.shape[1])]

        # Busca o nome das funções
        funcoes = pd.read_sql("SELECT id, descricao FROM SGDP_FUNCOES", db.engine, dtype="str")

        # Mapeia os IDs das funções para os nomes
        for col in df.columns:
            df[col] = df[col].map(funcoes.set_index('id')['descricao'])

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)