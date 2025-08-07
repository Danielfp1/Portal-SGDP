# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import sys
import os

# Imports de terceiros
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.Unidade import Unidade
from app.models.base.Modulacao import Modulacao
from app.models.base.Funcao import Funcao

def unidades_vigias():
    # Abrir a planilha
    df = pd.read_excel(r"C:\Users\06343161171\Desktop\SEDUC_UNIDADES.xlsx", "Table 1")

    # Cria uma lista, retira os nulos e transforma em inteiro
    lista_unidades = df['id'].dropna().map(int).to_list()

    placeholders = ','.join(['?'] * len(lista_unidades))

    # Query que busca os vigias nas determinadas unidades
    sql = f"""SELECT 
                m.vinculo_id,
                m.unidade_id,
                u.nome_analitico,
                m.funcao_id,
                f.descricao
            FROM 
                SGDP_MODULACOES m
            INNER JOIN 
                SGDP_UNIDADES u 
                ON u.id = m.unidade_id
            INNER JOIN
                SGDP_FUNCOES f
                ON f.id = m.funcao_id
            WHERE
                f.id IN (29, 335, 406, 667, 668, 721, 735)
            AND
                u.id IN ({placeholders})
            AND 
                (m.data_retirada > '2025-08-07' 
                OR
                m.data_retirada IS NULL) 
            ;
        """

    # Executa o sql e coloca em uma 
    vigias = pd.read_sql(sql, db.engine, dtype=str, params=tuple(lista_unidades))

    # Exporta uma planilha com os vigias e suas unidades
    vigias.to_excel("unidades_com_vigias.xlsx", index=False)

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        unidades_vigias()