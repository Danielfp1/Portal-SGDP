# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de servidores a serem checados."""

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
import pyodbc

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Conexão com base de dados temporária do Access
        conn = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\Enzo\Hudson\VERIFICACAO_FERIAS.accdb;")
        cursor = conn.cursor()

        # Lê os dados dos servidores lotados na centralizada
        df = pd.read_sql("""
                        SELECT 
                            vinculo.id,
                            servidor.cpf,
                            servidor.nome,
                            vinculo.vinculo,
                            cargo.descricao,
                            vinculo.situacao_vinculo,
                            vinculo.data_inicio,
                            vinculo.data_fim
                        FROM 
                            SGDP_SERVIDORES servidor
                        JOIN 
                            SGDP_VINCULOS vinculo 
                            ON servidor.id = vinculo.servidor_id
                        JOIN 
                            SGDP_CARGOS cargo 
                            ON vinculo.cargo_id = cargo.id
                        WHERE 
                            vinculo.situacao_vinculo NOT IN (
                                'Estagiário - Nível Superior - Livre Seleção',
                                'Estagiário - Nível Superior - Seleção SEAD',
                                'SEM VÍNCULO SEGPLAN'
                            );
                        """, db.engine)
        
        # Insere na base temporária
        for _, row in df.iterrows():
            print(f'Inserindo servidor: {row.nome}')
            cursor.execute("""INSERT INTO SERVIDORES (VINCULO_ID, CPF, NOME, VINCULO, CARGO, SITUACAO_VINCULO, DATA_INICIO, DATA_FIM) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                row.id, row.cpf, row.nome, row.vinculo, row.descricao, row.situacao_vinculo, row.data_inicio, row.data_fim)
        
        # Fecha a conexão
        conn.commit()
        conn.close()


        