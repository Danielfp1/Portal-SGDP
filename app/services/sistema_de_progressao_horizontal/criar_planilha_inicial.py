import os
from app.config.requests import requests_session
from flask import render_template
import pandas as pd
from datetime import datetime
def criar_planilha_inicial (funcoes, data):

    try:
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_horizontal/buscar_progressoes_mensais/{data}")
        response.raise_for_status()
        json = response.json()
    except:
        return render_template('ERRO: Falha no processamento de dados.') 

    professores = json['data']['professores']
    df_estendido = pd.DataFrame(professores)
    df_estendido = df_estendido[df_estendido['tipo_prof'].isin(funcoes)]
    df_estendido = df_estendido[['id', 'cpf', 'nome', 'vinculo', 'data_inicio', 'data_ultima_progressao', 'tipo_prof', 'referencia']]
    df_estendido['data_analise'] = datetime.strftime(datetime.strptime(data, "%Y-%m-%d"), "%d/%m/%Y")
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/RelatorioEstendidoPH.xlsx')
        df_estendido.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")

    df_padronizado = df_estendido[['cpf', 'vinculo', 'nome', ]].copy()

    # Adicionar uma nova coluna com base em lógica
    tipo_prof_map = {
    1: "P-I",  2: "P-II", 3: "P-III",  
    4: "P-IV", 5: "PA-A", 6: "PA-B",  
    7: "PA-C", 8: "PA-D", 9: "AAE-T",
    10: "AAE-A",
    }
    # Aplicar mapeamento da coluna 'tipo_prof'
    df_padronizado['cargo'] = df_estendido['tipo_prof'].map(tipo_prof_map)

    # Criar a coluna 'id' usando enumerate
    df_padronizado['id'] = range(1, len(df_padronizado) + 1)

    df_padronizado['referencia_atual'] = df_estendido['referencia']

    nova_coluna = []
    for index, row in df_estendido.iterrows():
       nova_coluna.append(chr(ord(row['referencia']) + 1))
    df_padronizado['nova_referencia'] = nova_coluna

    df_padronizado = df_padronizado[['id', 'cpf', 'vinculo', 'nome', 'cargo', 'referencia_atual', 'nova_referencia']]
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx')
        df_padronizado.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")