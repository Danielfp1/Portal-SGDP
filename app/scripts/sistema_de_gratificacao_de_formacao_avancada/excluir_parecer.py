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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text
import pandas as pd
from app.config.requests import requests_session

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_gratificacao_formacao_avancada.Processo import Processo

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Pega o arquivo que contém os candidatos rescindidos a pedido
        arquivo = rf"C:\Users\06343161171\Desktop\EXCLUIR_PARECER.xlsx"
        
        # Inicia o DF em uma variavel
        df_pss_a_pedido = pd.read_excel(arquivo)
        # df_pss_a_pedido = df_pss_a_pedido[df_pss_a_pedido["observacao"] == 'teste']

        contador = 0

        for i, row in df_pss_a_pedido.iterrows():
            contador += 1
            numero_processo = int(row['processo'])
            documento_parecer = int(row['documento_parecer'])

            logging.info(f"Executando o processo {contador}/{len(df_pss_a_pedido)}")

            processo = Processo.query.filter(Processo.processo==numero_processo).first()

            # Verifica se a inscrição existe
            if not processo:
                logging.info(f"O processo: {processo} Não foi encontrado!")
                continue

            response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sei_api/excluir_documento", json={"IdUnidade": '23073', 'ProtocoloDocumento': documento_parecer})
            
            data = response.json()

            if data['status'] == "error":
                logging.error(f"Erro ao excluir o parecer do processo: {numero_processo} - {documento_parecer}")
                continue

            processo.resposta_sei_parecer = ''
            processo.status = 'Aguardando criação dos documentos iniciais'
            db.session.commit()