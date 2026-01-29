# ======================================================================================================================
# Imports
# ======================================================================================================================

# Imports padrão (Python)
import pandas as pd
import sqlite3  # para ler e escrever Excel
import sys
import os
from datetime import datetime

# Imports de terceiros
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from openpyxl import load_workbook  # para escrever no Excel mantendo formatação
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo

from app.config.config import create_context


def buscar_vinculo(excel_path):
    
    """
    Entra no Excel, lê os CPFs e busca dentro do banco o mesmo CPF.
    Precisamos saber se a pessoa já está com a gente ou não.

    Passos:
    1. Ler Excel.
    2. Para cada CPF, buscar o servidor_id na tabela servidores.
    3. Verificar na tabela vinculos se a data de inicio bate com DATA_EFETIVO_EXERCICIO do Excel.
    4. Se bater, pegar o vinculo e adicionar na coluna 'VINCULOS' do Excel.
    """
    
    # Ler o Excel
    df = pd.read_excel(excel_path)
    
    # Lista para armazenar vinculos
    vinculos_list = []
    
    for i, r in df.iterrows():
        cpf = r['CPF']
        data_efetivo = pd.to_datetime(r['DATA_EFETIVO_EXERCICIO']).date()
    
        # Buscar servidor pelo CPF
        servidor = Servidor.query.filter_by(cpf=cpf).first()
    
        if servidor:
            # Buscar vinculo pelo servidor_id e data
            vinculo = (Vinculo.query.filter_by(servidor_id=servidor.id, data_inicio=data_efetivo).first())
            
            vinculos_list.append(vinculo.vinculo if vinculo else None)
        
    # Adiciona coluna no Excel
    df['VINCULOS'] = vinculos_list
    
     # Salva novo arquivo
    output_path = excel_path.replace(".xlsx", "_atualizado.xlsx")
    df.to_excel(output_path, index=False)
        
# Cria o contexto do app
app = create_context()
with app.app_context():
    data = datetime.now().strftime("%Y%m%d") 
    caminho_excel = f"Z:\SUPGDP\SISTEMA_SGDP\GRAD\EFETIVO_EXERCICIO\LISTA4_TURMA1\RelacaoServidores.xlsx"
    buscar_vinculo(caminho_excel)
