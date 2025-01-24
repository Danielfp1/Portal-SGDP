import os
from app.config.requests import requests_session
from flask import render_template
import pandas as pd

def criar_planilha_inicial ():
    try:
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_horizontal/buscar_progressoes_mensais")
        response.raise_for_status()
        json = response.json()
    except:
        return render_template('ERRO: Falha no processamento de dados.') 
    
    professores = json['data']['professores']
    df = pd.DataFrame(professores)

    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx')
        df.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")