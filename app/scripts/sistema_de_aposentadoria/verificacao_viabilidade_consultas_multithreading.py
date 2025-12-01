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
import threading
from queue import Queue, Empty
import requests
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
from app.utils.multiprocessing_utils import _split_list_into_chunks, criar_threads, criar_processos

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


def consultar_documentos_processo(processos, unidade, result_queue):
    """
    Consulta os documentos de um processo específico.

    Args:
        unidade (int): Código da unidade.
        processos (list): Números dos processos.
    """
    
    # Busca os documentos de cada processo
    for processo in processos:
        documentos_processo = requisicao_listar_documentos_processo(unidade, processo)
        documentos[processo] = documentos_processo["data"]
        
        # Consulta os documentos de cada processo
        for doc in documentos_processo["data"]:
            d = requisicao_consultar_documento(unidade, doc, "S", "S", "S", "S", "S")
            logging.info(f'Unidade {unidade} - Processo {processo} - {doc}.')
            
    # Adiciona os resultados na fila
    result_queue.put(processos)
                  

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
            
            # Divide a lista de processos em partes para processamento paralelo
            chunks = _split_list_into_chunks(processos, 4)
            result_queue = Queue()
            
            # Inicia os processos para buscar os afastamentos
            threads = []
            for chunk in chunks:
                t = threading.Thread(target=consultar_documentos_processo, args=(chunk, unidade, result_queue))
                threads.append(t)
                t.start()

            # Aguarda a conclusão de todos os processos
            for t in threads:
                t.join()
                
            logging.info(f'Tempo total de execução: {time.time() - start_time} segundos.')