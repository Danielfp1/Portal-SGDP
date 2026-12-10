import pandas as pd
import os
from datetime import datetime
from sqlalchemy import create_engine
import urllib

def calculo_tempo_afastamento():
    # Caminho do banco de dados Access
    # db_path = r"C:\Users\70462036103\Documents\Database1.accdb"
    db_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb"

    # Criar a string de conexão no formato aceito pelo SQLAlchemy
    connection_string = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        f"DBQ={db_path};"
    )
    
    # Codificar a string para o formato correto
    connection_url = f"access+pyodbc:///?odbc_connect={urllib.parse.quote_plus(connection_string)}"

    # Criar engine do SQLAlchemy
    engine = create_engine(connection_url)
    
    # Pegando todos os vinculos
    data_zero = datetime.strptime("01/01/1900", "%d/%m/%Y")
    vinculo_query = f"SELECT DISTINCT vinculo FROM ResultadoBuscarAfastamentos WHERE invalidado = #{data_zero}#"
    vinculos = pd.read_sql(vinculo_query, engine)
    dados_progressao = pd.read_excel("C:\\Users\\70462036103\\Desktop\\RelatorioEstendidoPH.xlsx", engine="openpyxl") 
    
    # dataframe onde vou armazenar os resultados
    df = pd.DataFrame()
    colunas = ["vinculo", "total_dias"]
    df_afastamentos = pd.DataFrame(columns=colunas)
    # Percorrendo todos os vinculos
    i = 0
    for vinculo in vinculos.itertuples():
        vinculo_valor = vinculo.vinculo 
        data_inicio = datetime.strptime("01/03/2023", "%d/%m/%Y")
        data_fim = datetime.strptime("01/04/2025", "%d/%m/%Y")
        query = f"""
            SELECT 
                vinculo, inicio, fim 
            FROM 
                ResultadoBuscarAfastamentos
            WHERE
                invalidado = #{data_zero}#
            AND
                vinculo = '{vinculo_valor}'
            AND
                fim >= #{data_inicio.strftime("%Y-%m-%d")}#
            AND
            (
                ocorr = 'Licença para Tratamento de Saúde - RGPS (INSS)'
            OR
                ocorr = 'Licença para Tratamento de Saúde'
            OR
                ocorr = 'Prorrogação de Licença para Tratamento de Saúde'
            OR
                ocorr = 'Prorrogação de Licença para Tratamento de Saúde - Decisão Judicial '
            )   
            """
        vinculo_df = pd.read_sql(query, engine)
        total_dias = 0 
        for row in vinculo_df.itertuples():
            inicio =  max(row.inicio, data_inicio) 
            fim = min(row.fim, data_fim)
            total_dias += (fim - inicio).days
        # Depois de calcular o total dias, devo tirar o total de dias que ele tem a mais que os 24 meses da ultima progressao
        dados_servidor = dados_progressao[dados_progressao["vinculo"] == int(vinculo_valor)]
        data_analise = dados_servidor["data_analise"].values[0]
        data_ultima_prog = dados_servidor["data_ultima_progressao"].values[0]
        data_ultima_prog = datetime.strptime(data_ultima_prog, "%d/%m/%Y") if not pd.isna(data_ultima_prog) else datetime.strptime("01/01/1900", "%d/%m/%Y")
        data_planejada_prog = datetime.strftime(datetime(data_ultima_prog.year + 2, data_ultima_prog.month, data_ultima_prog.day), "%d/%m/%Y")
        dias_a_mais = (datetime.strptime(data_analise, "%d/%m/%Y") - datetime.strptime(data_planejada_prog, "%d/%m/%Y")).days

        df_afastamentos = pd.concat([df_afastamentos, pd.DataFrame([[vinculo_valor, total_dias, dias_a_mais, (total_dias - dias_a_mais)]], columns=["vinculo", "total_dias", "dias_a_mais", "diferenca"])], ignore_index=True)
        i += 1
        print(f"Vinculo {i} de {len(vinculos)} - {vinculo_valor} - {total_dias} dias")

    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ContagemTempoAfastamento.xlsx')
        df_afastamentos.to_excel(caminho_arquivo, index=False)
    except Exception as e:
        print(f"Error: {e}")

calculo_tempo_afastamento()