from datetime import datetime
from sqlalchemy import text
import pandas as pd

def atualizar_progressoes (engine):
    errcount = 0
    data_agora = datetime.now()
    #Registros = get_df("SELECT [Vínculo] as vinculo, [CPF] as cpf, [Data Início] as data_inicico FROM ProgHorizontal012025")
    Registros = pd.read_excel("C:\\Users\\70462036103\\Desktop\\Progressao Horizontal  - Registros\\022025 - Adm Tecnicos\\PH Fevereiro AdmTecnico.xlsx", engine="openpyxl") 
    with engine.connect() as connection:
        for registro in Registros.itertuples():
            # cpf_formatado = str(int(registro.cpf)).zfill(11)
            # cpf_formatado = f"{cpf_formatado[:3]}.{cpf_formatado[3:6]}.{cpf_formatado[6:9]}-{cpf_formatado[9:]}"
            params = {
                "cpf": registro.cpf,
                "vinculo": str(int(registro.vinculo)),
                "data_ultima_progressao": datetime.strptime("01/04/2025", "%d/%m/%Y"),
                "atualizado_em": data_agora,
                "referencia_nova": registro.nova_referencia 
            }
            sql_update = """
                UPDATE 
                    SGDP_SISTEMA_PROGRESSAO_HORIZONTAL 
                SET
                    data_ultima_progressao = :data_ultima_progressao,
                    atualizado_em = :atualizado_em,
                    referencia = :referencia_nova
                WHERE
                    cpf = :cpf
                AND
                    vinculo = :vinculo
            """
            try:
                connection.execute(text(sql_update), params)
            except Exception as e:
                print(f"Insercao Progressao: Erro ao inserir o registro {params["cpf"]}: {e}")
                errcount += 1
        connection.commit()     
    print(f"Fim insercao Progressao - Total de {errcount} erros.")

atualizar_progressoes()