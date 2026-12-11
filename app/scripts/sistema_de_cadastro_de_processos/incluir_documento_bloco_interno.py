# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Inclusão de Processos em Bloco via Excel
1. Lê a lista de processos de um arquivo Excel.
2. Para cada processo, executa a inclusão no bloco alvo.
"""

import sys
import os
import time
import logging
import pandas as pd
import requests

# Configuração de Log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("log_inclusao_bloco_excel.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Configurações
# ==================================================================================================================================================================

BASE_URL = "https://sgdp.dev.educacao.go.gov.br/api/sei_api"
ID_UNIDADE = "12482" # supvf
ID_BLOCO_ALVO = "1968042"  
EXCEL_PATH = r"C:\Users\70462036103\Documents\bloco_interno_promocao.xlsx"
TOKEN = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def get_session():
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + TOKEN
    })
    return session

def limpar_formatacao(valor):
    """Remove pontos, traços e barras."""
    if not valor: return ""
    return str(valor).replace('.', '').replace('-', '').replace('/', '').strip()

# ==================================================================================================================================================================
# Funções de API
# ==================================================================================================================================================================

def incluir_documento_bloco(numero_processo):
    # """Inclui o processo no bloco especificado."""
    # url = f"{BASE_URL}/incluir_processo_bloco"

    # payload = {
    #     "IdUnidade": ID_UNIDADE,
    #     "IdBloco": ID_BLOCO_ALVO,
    #     "ProtocoloProcedimento": numero_processo
    # }

    # session = get_session()
    # try:
    #     resp = session.post(url, json=payload, )
    #     if resp.status_code == 200:
    #         data = resp.json()
    #         if data.get("status") == "success":
    #             logging.info(f" ✅ Processo {numero_processo} incluído no bloco {ID_BLOCO_ALVO}.")
    #         else:
    #             logging.error(f" ❌ Falha ao incluir processo {numero_processo}: {data.get('message')}")
    #     else:
    #         logging.error(f" ❌ Erro HTTP {resp.status_code} para o processo {numero_processo}")
    # except Exception as e:
    #     logging.error(f" ❌ Exceção ao processar {numero_processo}: {e}")

    session = get_session()

    url_concluir = f"{BASE_URL}/concluir_processo"

    payload_concluir = {
        "IdUnidade": ID_UNIDADE,
        "ProtocoloProcedimento": numero_processo
    }
    try:
        resp_concluir = session.post(url_concluir, json=payload_concluir)
        if resp_concluir.status_code == 200:
            data = resp_concluir.json()
            if data.get("status") == "success":
                logging.info(f" ✅ Processo {numero_processo} concluído.")
                return True
            else:
                logging.error(f" ❌ Falha ao concluir processo {numero_processo}: {data.get('message')}")
        else:
            logging.error(f" ❌ Erro HTTP concluir {resp_concluir.status_code} para o processo {numero_processo}")
    except Exception as e:
        logging.error(f" ❌ Exceção ao processar {numero_processo}: {e}")

    return False

# ==================================================================================================================================================================
# Lógica Principal
# ==================================================================================================================================================================

def processar_inclusao_via_excel():
    """
    Lê o Excel e itera sobre a coluna 'PROCESSO'.
    """
    if not os.path.exists(EXCEL_PATH):
        logging.error(f"Arquivo Excel não encontrado em: {EXCEL_PATH}")
        return

    try:
        logging.info(f"📊 Lendo arquivo: {EXCEL_PATH}")
        df = pd.read_excel(EXCEL_PATH)
        
        if 'PROCESSO' not in df.columns:
            logging.error("A coluna 'PROCESSO' não foi encontrada no Excel.")
            return

        # Remove valores nulos da coluna
        lista_eventos = df['PROCESSO'].dropna().tolist()
        total = len(lista_eventos)
        
        logging.info(f"Foram encontrados {total} eventos para processar.")

        sucessos = 0
        for i, evento in enumerate(lista_eventos):
            numero_processo = str(evento).strip()
            logging.info(f"[{i+1}/{total}] Processando: {numero_processo}")
            
            if incluir_documento_bloco(numero_processo):
                sucessos += 1
            
            # Pequena pausa para evitar bloqueio por excesso de requisições
            time.sleep(0.3)

        logging.info("="*50)
        logging.info(f"RESUMO: {sucessos}/{total} processos incluídos com sucesso.")
        logging.info("="*50)

    except Exception as e:
        logging.error(f"Erro ao ler o Excel ou processar dados: {e}")

if __name__ == "__main__":
    # Como é um script de automação direta, não há necessidade de create_context 
    # a menos que você precise acessar modelos do banco de dados local.
    processar_inclusao_via_excel()