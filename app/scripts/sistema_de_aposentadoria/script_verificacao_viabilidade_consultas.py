# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os processos sem interessados na unidade SEDUC/SUAP-06631."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import logging
import time
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.sei_API_utils import *

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Configura o token de autenticação
        requisicao_set_authentication_token()

        # Busca todos os processos e documentos das unidades
        start_time = time.time()
        processos = []
        documentos = {}
        for unidade in [6631]: # [21128,21127,18754,21129,16003,11159,10994,11158,21126,15916,6631,6627,6628,6634,6630,12483,18778,6633,12479,12482,22414]:
            
            # Busca os processos da unidade
            processos_unidade = requisicao_listar_processos_unidade(unidade)
            processos.extend(processos_unidade["data"])

            # Busca os documentos de cada processo
            for processo in processos_unidade["data"]:
                documentos_processo = requisicao_listar_documentos_processo(unidade, processo)
                documentos[processo] = documentos_processo["data"]
                
                # Consulta os documentos de cada processo
                for doc in documentos_processo["data"]:
                    d = requisicao_consultar_documento(unidade, doc, "S", "S", "S", "S", "S")
                    logging.info(f'Unidade {unidade} - Processo {processo} - {doc}.')
            
        logging.info(f'Tempo total de execução: {time.time() - start_time} segundos.')
