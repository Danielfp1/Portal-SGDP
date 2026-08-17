import pandas as pd
import os
from datetime import datetime
from sqlalchemy import text
from app.config.db import db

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

    # Definimos a query apenas como um objeto text (sem executar ainda)
    sql_query = text("""
        UPDATE 
            SGDP_SISTEMA_PROGRESSAO_HORIZONTAL 
        SET
            tipo_prof              = :tipo_prof,
            data_ultima_progressao = :data_ultima_progressao,
            atualizado_em          = :atualizado_em,
            referencia             = :referencia_nova
        WHERE
            cpf = :cpf
        AND
            vinculo = :vinculo
    """)

    # Usamos db.session diretamente (padrão Flask-SQLAlchemy)
    for registro in Registros.itertuples():
        try:
            # Limpeza e mapeamento do cargo
            cargo_str = str(registro.cargo).strip()
            tipo_prof_id = tipo_prof_inverse.get(cargo_str)
            
            # Tratamento de data (converte se vier como string do Excel)
            data_prog = registro.proxima_data_progressao
            if isinstance(data_prog, str):
                data_prog = datetime.strptime(data_prog, "%d/%m/%Y")

            params = {
                "cpf": str(registro.cpf).strip(),
                "vinculo": str(int(registro.vinculo)),
                "tipo_prof": tipo_prof_id,
                "data_ultima_progressao": data_prog,
                "atualizado_em": data_agora,
                "referencia_nova": str(registro.nova_referencia).strip()
            }
            
            # Execução direta via session
            db.session.execute(sql_query, params)
            sucesso_count += 1

            # Commit parcial para performance e segurança
            if sucesso_count % 50 == 0:
                db.session.commit()

        except Exception as e:
            print(f"Erro ao atualizar registro CPF {registro.cpf}: {e}")
            errcount += 1
            db.session.rollback() # Reverte apenas o registro que deu erro
                
    # Efetiva as transações restantes no banco de dados
    db.session.commit()     
        
    return {"sucesso": sucesso_count, "erros": errcount}