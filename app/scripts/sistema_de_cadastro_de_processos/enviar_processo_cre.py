# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Envio de Processos (Reformar VII)
1. Ler Excel ('processos_cre.xlsx').
2. Ler colunas 'PROCESSO' e 'MDL'.
3. Executar serviço 'enviar_processo' para cada registro.
"""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os
import time
import logging
import pandas as pd
import requests

# Imports locais (Adaptado para seu ambiente)
try:
    from app.config.db import db
except ImportError:
    # Ajuste de path para rodar como script standalone
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# Configuração de Log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("log_fluxo_sei_reformar.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Configurações e Variáveis Globais
# ==================================================================================================================================================================

# Caminho do arquivo Excel
EXCEL_PATH = r"C:\Users\70462036103\Documents\processos_cre.xlsx"

# Base URL
API_URL = "https://sgdp.educacao.go.gov.br/api/sei_api/enviar_processo"

# Token (Hardcoded conforme solicitado)
TOKEN = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

# ID da Unidade Origem
ID_UNIDADE_ORIGEM = "16079"

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def carregar_dados_excel(caminho):
    if not os.path.exists(caminho):
        logging.error(f"Arquivo não encontrado: {caminho}")
        sys.exit(1)
    try:
        # Lê o Excel
        df = pd.read_excel(caminho)
        
        # Limpa nomes das colunas
        df.columns = df.columns.str.strip().str.upper()
        
        # Verifica colunas obrigatórias
        required_cols = ['PROCESSO', 'MDL']
        for col in required_cols:
            if col not in df.columns:
                logging.error(f"Coluna obrigatória '{col}' não encontrada no Excel.")
                sys.exit(1)
        
        # Converte para string
        df = df.astype(str)
        
        # Filtra linhas onde PROCESSO e MDL não são vazios/nan
        df_filtrado = df[
            (df['PROCESSO'].notna()) & (df['PROCESSO'] != 'nan') & (df['PROCESSO'] != '') &
            (df['MDL'].notna()) & (df['MDL'] != 'nan') & (df['MDL'] != '')
        ].copy()
        
        logging.info(f"Arquivo carregado. {len(df_filtrado)} registros válidos para envio.")
        return df_filtrado
        
    except Exception as e:
        logging.error(f"Erro ao ler Excel: {e}")
        sys.exit(1)

# ==================================================================================================================================================================
# Função de Envio
# ==================================================================================================================================================================

def enviar_processo(protocolo, unidade_destino):
    
    # Prepara a sessão com o Token
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + TOKEN
    })

    # Remove '.0' se o Excel leu o ID como float (ex: "6631.0" -> "6631")
    if unidade_destino.endswith('.0'):
        unidade_destino = unidade_destino.replace('.0', '')
    
    # Remove formatação do processo se necessário (apenas números)
    if protocolo.endswith('.0'):
        protocolo = protocolo.replace('.0', '')

    payload = {
        "IdUnidade": ID_UNIDADE_ORIGEM,
        "ProtocoloProcedimento": protocolo,
        "UnidadesDestino": [unidade_destino], # Deve ser uma lista
        "SinManterAbertoUnidade": "N",
        "SinRemoverAnotacao": "N",
        "SinEnviarEmailNotificacao": "N",
        "DataRetornoProgramado": "",
        "DiasRetornoProgramado": "",
        "SinDiasUteisRetornoProgramado": "N",
        "SinReabrir": "N"
    }

    try:
        logging.info(f"  Enviando Processo {protocolo} para Unidade {unidade_destino}...")
        
        token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

        requests_session = requests.Session()
        requests_session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token
        })

        resp = requests_session.post(API_URL, json=payload)
        
        if resp.status_code == 200:
            data = resp.json()
            # Verifica sucesso (API SEI geralmente retorna status: success ou true)
            if data.get("status") == "success" or data.get("sucesso") is True:
                logging.info(f"  ✅ SUCESSO: Processo enviado.")
                return True
            else:
                logging.error(f"  ❌ ERRO LÓGICO API: {data.get('message', data)}")
        else:
            logging.error(f"  ❌ ERRO HTTP {resp.status_code}: {resp.text}")
            
    except Exception as e:
        logging.error(f"  ❌ EXCEÇÃO: {e}")

    return False

# ==================================================================================================================================================================
# Execução Principal
# ==================================================================================================================================================================

def processar_envios():
    logging.info("Carregando arquivo Excel...")
    
    df_filtrado = carregar_dados_excel(EXCEL_PATH)
    
    total = len(df_filtrado)
    sucessos = 0
    erros = 0
    
    print(f"\nIniciando envio de {total} processos...\n")
    
    for index, row in df_filtrado.iterrows():
        processo = row['PROCESSO']
        mdl = row['MDL'] # ID da Unidade Destino
        
        logging.info(f"--- Processando Item {index + 1}/{total} ---")
        
        if enviar_processo(processo, mdl):
            sucessos += 1
        else:
            erros += 1
            
        # Pausa para não sobrecarregar a API
        time.sleep(1) 

    print("="*50)
    print(f"RESUMO FINAL:")
    print(f"Total: {total}")
    print(f"Sucessos: {sucessos}")
    print(f"Erros: {erros}")
    print("="*50)

def main():
    """
    Função principal que configura o contexto da aplicação Flask e inicia o processamento.
    """
    # Cria o contexto do app (mesmo que não use banco, é boa prática manter o padrão)
    app = create_context()
    with app.app_context():
        processar_envios()

if __name__ == "__main__":
    main()