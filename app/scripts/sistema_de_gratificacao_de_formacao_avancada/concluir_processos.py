# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
import time

# Imports de terceiros
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
from app.config.config import create_context
from app.config.requests import requests_session
from app.config.db import db
from app.models.sistema_de_gratificacao_formacao_avancada.Processo import Processo

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def concluir_processos_sei():
    
    # Busca os processos que estão aberto
    df_processos_abertos = pd.read_excel(r"C:\Users\06343161171\Desktop\Resultados_Processos_Concluidos_CEAT.xlsx")

    # Converte a culuna de processo para string
    df_processos_abertos['processo'] = df_processos_abertos['processo'].astype(str)

    # Busca os processos que já foi encerrados no sistema
    processos = Processo.query.filter(Processo.ref_pagamento.is_not(None)).all()

    # Cria um dicionário com os processos pagos
    processos_pagos = [
        {"processo": processo.processo}for processo in processos
    ]

    # Cria um dataframe com os processos pagos
    df_processos_para_concluir = pd.DataFrame(processos_pagos)

    # Faz o merge dos dataframes para encontrar os processos que estão abertos e pagos
    df_processos_para_concluir = df_processos_para_concluir.merge(df_processos_abertos, how='inner', on='processo')
    # df_processos_para_concluir['status'] = "Aberto"

    # Autenticação na API
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao', json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}, headers={"Content-Type": "application/json"})
    data = response.json()
    requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})

    # Conclui os processos
    for i, row in df_processos_para_concluir.iterrows():
        # Verifica o status
        if row['status'] == "Concluído":
            continue

        # Chama a API para concluir o processo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/concluir_processo", json={'IdUnidade': 23073, 'ProtocoloProcedimento': row['processo']})
        data = response.json()

        # Verifica o status
        if data['status']=='success':
            # Atualiza o status no dataframe
            df_processos_para_concluir.at[i, 'status'] = "Concluído"

    # Salva o resultado em um arquivo excel
    df_processos_para_concluir.to_excel(r"C:\Users\06343161171\Desktop\Resultados_Processos_Concluidos_CEAT.xlsx", index=False)


if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao', json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}, headers={"Content-Type": "application/json"})
        data = response.json()
        requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})

        # Executa a função
        concluir_processos_sei()