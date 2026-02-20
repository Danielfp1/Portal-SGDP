# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
# Imports padrões
import logging
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Pega o arquivo que contém os candidatos rescindidos a pedido
        arquivo = rf"C:\Users\06343161171\Documents\PSS_RESCINDIDOS_A_PEDIDO.xlsx"
        
        # Inicia o DF em uma variavel
        df_pss_a_pedido = pd.read_excel(arquivo, dtype={"cpf": str})
        # df_pss_a_pedido = df_pss_a_pedido[df_pss_a_pedido["observacao"] == 'teste']

        contador = 0

        for i, row in df_pss_a_pedido.iterrows():
            contador += 1
            cpf = row['cpf']
            logging.info(f"Executando o servidor {contador}/{len(df_pss_a_pedido)}")

            inscricao = Inscricao.query.filter(Inscricao.cpf==cpf).first()

            # Verifica se a inscrição existe
            if not inscricao:
                logging.info(f"O servidor do CPF: {cpf} Não foi encontrado!")
                continue

            # Marca a flag e define a observação
            if(row['flag_nao_retornar_banco'] == True):
                inscricao.flag_nao_retornar_banco = True
            
            inscricao.observacao = row['observacao'] if not pd.isna(row['observacao']) else None
            db.session.commit()