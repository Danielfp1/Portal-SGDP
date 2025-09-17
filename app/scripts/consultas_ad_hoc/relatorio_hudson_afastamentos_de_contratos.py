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

        # Lê os dados com o Pandas
        df = pd.read_sql("""
                        SELECT
                            v.situacao_vinculo,
                            v.vinculo,
                            s.cpf,
                            s.nome,
                            o.*,
                            DATEDIFF(day, o.data_de_inicio, o.data_de_termino) AS duracao_em_dias
                        FROM SGDP_OCORRENCIAS o
                        JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
                        JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                        WHERE 
                        (v.situacao_vinculo = 'Contratado Temporário' OR v.situacao_vinculo = 'CONTRATO TEMPORÁRIO')
                        AND (v.data_fim IS NULL OR v.data_fim > GETDATE())
                        AND o.grupo_de_ocorrencia = 'Afastamento' 
                        AND o.data_de_termino > GETDATE() 
                        AND DATEDIFF(day, o.data_de_inicio, o.data_de_termino) >= 30
                        AND o.data_de_invalidacao IS NULL
                        """, db.engine)
        
        df.to_excel("relatorio.xlsx", index=False)