import os
import pandas as pd
from datetime import datetime

def criar_planilha_sead ():
    # Pego as informacoes principais da planilha na area de trabalho e formatando-as
    df_planilha = pd.read_excel(os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx'), engine='openpyxl') 
    df = df_planilha[['cpf', 'vinculo', 'cargo', 'referencia_atual']]
    df['cpf'] = df['cpf'].str.replace(r'[.-]', '', regex=True)
    df['vinculo'] = df['vinculo'].astype(str).str.zfill(8)
    df['referencia_atual'] = '   ' + df['referencia_atual']
    tipo_prof_map = {
    "P-I": 1, "P-II": 2, "P-III": 3,  
    "P-IV": 4, "PA-A": 5, "PA-B": 6,  
    "PA-C": 7, "PA-D": 8, "AAE-T": 9,
    "AAE-A": 10,
    }
    df['cargo'] = df['cargo'].map(tipo_prof_map).astype(str).str.zfill(6)
    # Criando e formatando as outras colunas
    df['Órgão (9)'] = 6
    df['Órgão (9)'] = df['Órgão (9)'].astype(str).str.zfill(9)
    df['Data Início Ocorrência (8)'] = datetime.strptime("01/02/2025", "%d/%m/%Y").strftime("%d%m%Y")
    df['Tipo Ocorrência (4)'] = 816
    df['Tipo Ocorrência (4)'] = df['Tipo Ocorrência (4)'].astype(str).str.zfill(4)
    df['Tipo Diploma Legal (2)'] = 1
    df['Tipo Diploma Legal (2)'] = df['Tipo Diploma Legal (2)'].astype(str).str.zfill(2)
    df['Número Diploma Legal (30)'] = 13909
    df['Número Diploma Legal (30)'] = df['Tipo Diploma Legal (2)'].astype(str).str.zfill(30)
    df['Data Publicação Diploma Legal (8)'] = datetime.strptime("25/09/2001", "%d/%m/%Y").strftime("%d%m%Y")
    df['Data Vigência Diploma Legal (8)'] = datetime.strptime("25/09/2001", "%d/%m/%Y").strftime("%d%m%Y")
    df['Data Enquadramento (8)'] = datetime.strptime("01/02/2025", "%d/%m/%Y").strftime("%d%m%Y")
    df['Código do Grupo Cargo (3)'] = 1
    df['Código do Grupo Cargo (3)'] = df['Código do Grupo Cargo (3)'].astype(str).str.zfill(3)
    df['Referência 2 (4)'] = ''
    df['Referência 3 (4)'] = ''
    df['Seql Atividade Função (5)'] = ''
    df['Identificador do órgão de origem onde deve ser buscada a nova vaga a ser ocupada no cargo novo (9)'] = ''
    df['Data direito à evolução funcional (8)'] = datetime.strptime("31/01/2025", "%d/%m/%Y").strftime("%d%m%Y") 
    df.rename(columns={'cpf': 'CPF (11)', 'vinculo': 'Código do Vínculo (8)', 'cargo': 'Código Cargo (6)', 'referencia_atual': 'Referência 1 (4)'}, inplace=True)
    # Ordenando a planilha
    df_finalizado = df[['Órgão (9)', 'Código do Vínculo (8)', 'CPF (11)', 'Data Início Ocorrência (8)', 'Tipo Ocorrência (4)', 'Tipo Diploma Legal (2)', 'Número Diploma Legal (30)', 'Data Publicação Diploma Legal (8)', 'Data Vigência Diploma Legal (8)', 'Data Enquadramento (8)', 'Código do Grupo Cargo (3)', 'Referência 1 (4)', 'Referência 2 (4)', 'Referência 3 (4)', 'Seql Atividade Função (5)', 'Identificador do órgão de origem onde deve ser buscada a nova vaga a ser ocupada no cargo novo (9)', 'Data direito à evolução funcional (8)']]
    #Criando a planilha
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/PlanilhaFormatadaSEAD.xlsx')
        df_finalizado.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")