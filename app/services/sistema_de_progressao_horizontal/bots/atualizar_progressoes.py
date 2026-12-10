import pandas as pd
import os
from datetime import datetime
from sqlalchemy import text
from app.config.db import db
from app.config.requests import requests_session

def atualizar_progressoes(mes, ano):
    errcount = 0
    sucesso_count = 0
    data_agora = datetime.now()

    # CONSTRUÇÃO DINÂMICA DO CAMINHO (Usando fr para f-string + raw string)
    pasta_mes_ano = f"{mes}{ano} - Magistério"
    caminho_arquivo = fr"Z:\SUPGDP\SISTEMA_SGDP\Gabriel\Progressao Horizontal  - Registros\{ano}\{pasta_mes_ano}\ProgHorizontal.xlsx"

    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

    # Lê o arquivo
    Registros = pd.read_excel(caminho_arquivo, engine="openpyxl")

    tipo_prof_map = {
        1: "P-I",  2: "P-II", 3: "P-III",  
        4: "P-IV", 5: "PA-A", 6: "PA-B",  
        7: "PA-C", 8: "PA-D", 9: "AAE-T",
        10: "AAE-A",
    }
    tipo_prof_inverse = {v: k for k, v in tipo_prof_map.items()}

    # 3. Construção do Payload JSON
    payload_registros = []

    for registro in Registros.itertuples():
        cargo_str = str(registro.cargo).strip()
        tipo_prof_id = tipo_prof_inverse.get(cargo_str)

        # data_prog = registro.proxima_data_progressao
        
        # # Sanitização de Datas para envio via JSON
        # if pd.isna(data_prog):
        #     data_prog_str = None
        # elif isinstance(data_prog, datetime):
        #     data_prog_str = data_prog.strftime("%Y-%m-%d")
        # elif isinstance(data_prog, str):
        #     try:
        #         # Tenta converter do padrão brasileiro para o ISO 8601
        #         data_prog_str = datetime.strptime(data_prog, "%d/%m/%Y").strftime("%Y-%m-%d")
        #     except ValueError:
        #         data_prog_str = data_prog # Fallback caso a string seja fora do padrão
        # else:
        #     data_prog_str = str(data_prog)

        payload_registros.append({
            "cpf": str(registro.cpf).strip(),
            "vinculo": str(int(registro.vinculo)),
            "tipo_prof": tipo_prof_id,
            "data_ultima_progressao": f"{ano}-{mes}-01",
            "referencia_nova": str(registro.nova_referencia).strip()
        })

    # 4. Envio para a API
    # O ideal é usar o requests_session se você tiver autenticação JWT configurada
    response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_horizontal/salvar_progressoes",
        json={"registros": payload_registros}
    )

    if response.status_code != 200:
        raise Exception(f"Erro ao comunicar com a API: {response.text}")

    return response.json()

    # # Definimos a query apenas como um objeto text (sem executar ainda)
    # sql_query = text("""
    #     UPDATE 
    #         SGDP_SISTEMA_PROGRESSAO_HORIZONTAL 
    #     SET
    #         tipo_prof              = :tipo_prof,
    #         data_ultima_progressao = :data_ultima_progressao,
    #         atualizado_em          = :atualizado_em,
    #         referencia             = :referencia_nova
    #     WHERE
    #         cpf = :cpf
    #     AND
    #         vinculo = :vinculo
    # """)

    # # Usamos db.session diretamente (padrão Flask-SQLAlchemy)
    # for registro in Registros.itertuples():
    #     try:
    #         # Limpeza e mapeamento do cargo
    #         cargo_str = str(registro.cargo).strip()
    #         tipo_prof_id = tipo_prof_inverse.get(cargo_str)
            
    #         # Tratamento de data (Trata NaT do pandas e strings do Excel)
    #         data_prog = registro.proxima_data_progressao
            
    #         if pd.isna(data_prog):  # Pega NaT, NaN ou None
    #             data_prog = None
    #         elif isinstance(data_prog, str):
    #             data_prog = datetime.strptime(data_prog, "%d/%m/%Y")

    #         params = {
    #             "cpf": str(registro.cpf).strip(),
    #             "vinculo": str(int(registro.vinculo)),
    #             "tipo_prof": tipo_prof_id,
    #             "data_ultima_progressao": data_prog,
    #             "atualizado_em": data_agora,
    #             "referencia_nova": str(registro.nova_referencia).strip()
    #         }
            
    #         # Execução direta via session
    #         db.session.execute(sql_query, params)
    #         sucesso_count += 1

    #         # Commit parcial para performance e segurança
    #         if sucesso_count % 50 == 0:
    #             db.session.commit()

    #     except Exception as e:
    #         print(f"Erro ao atualizar registro CPF {registro.cpf}: {e}")
    #         errcount += 1
    #         db.session.rollback() # Reverte apenas o registro que deu erro
                
    # # Efetiva as transações restantes no banco de dados
    # db.session.commit()     
        
    # return {"sucesso": sucesso_count, "erros": errcount}