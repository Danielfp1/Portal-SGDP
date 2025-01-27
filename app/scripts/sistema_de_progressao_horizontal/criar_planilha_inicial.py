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
    df_estendido = pd.DataFrame(professores)
    
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/RelatorioEstendidoPH.xlsx')
        df_estendido.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")

    df_padronizado = df_estendido[['vinculo', 'nome', ]].copy()

    # Adicionar uma nova coluna com base em lógica
    nova_coluna = []
    for index, row in df_estendido.iterrows():
        # Lógica personalizada para a nova coluna
        if row['tipo_prof'] == 1:
            nova_coluna.append('P-I')
        elif row['tipo_prof'] == 2:
            nova_coluna.append('P-II')
        elif row['tipo_prof'] == 3:
            nova_coluna.append('P-III')
        elif row['tipo_prof'] == 4:
            nova_coluna.append('P-IV')
        elif row['tipo_prof'] == 5:
            nova_coluna.append('PA-A')
        elif row['tipo_prof'] == 6:
            nova_coluna.append('PA-B')
        elif row['tipo_prof'] == 7:
            nova_coluna.append('PA-C')    
        elif row['tipo_prof'] == 8:
            nova_coluna.append('PA-D')
    df_padronizado['cargo'] = nova_coluna

    df_padronizado['referencia_atual'] = df_estendido['referencia']

    nova_coluna = []
    for index, row in df_estendido.iterrows():
        # Lógica personalizada para a nova coluna
        if row['cargo'] != 3 and row['cargo'] != 4 and row['referencia'] == 1:
            nova_coluna.append('P-I')
        elif row['referencia'] == 2:
            nova_coluna.append('P-II')
        elif row['referencia'] == 3:
            nova_coluna.append('P-III')
        elif row['referencia'] == 4:
            nova_coluna.append('P-IV')
        elif row['referencia'] == 5:
            nova_coluna.append('PA-A')
        elif row['referencia'] == 6:
            nova_coluna.append('PA-B')
        elif row['referencia'] == 7:
            nova_coluna.append('PA-C')    
        elif row['referencia'] == 8:
            nova_coluna.append('PA-D')
    df_padronizado['cargo'] = nova_coluna

    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx')
        df_padronizado.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")