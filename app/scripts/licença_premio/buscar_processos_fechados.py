# Imports padrões
import os
import sys
import logging
import pandas as pd

# Imports de terceiros
from sqlalchemy import text

# Imports locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from app.config.db import db
from app.config.config import create_context
from app.utils.sei_API_utils import requisicao_consultar_processo
from app.config.requests import requests_session



def atualizar_requests_session_tokenJWT():
    try:
        if not os.getenv("TOKEN_JWT"):
            raise ValueError("Nenhum \"TOKEN_JWT\" encontrado na .env. Certifique-se de adicionar sua autorização a .env.")

        requests_session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.getenv("TOKEN_JWT")}"
        })
    except Exception as e:
        logging.error("Não foi possível atualizar a requests_session com o token JWT. Erro: %s", e)
        raise Exception("Não foi possível atualizar a requests_session com o token JWT.")


if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()
    CAMINHO_SAIDA = r""

    # Cria o contexto do app
    with app.app_context():
        id_unidade = 12479

        try:
            query = (
                """
                    SELECT
                        processo
                    FROM
                        SGDP_SISTEMA_LP_PROCESSOS
                    WHERE
                        status_id <> :placeholder_status_id
                """
            )
            query = db.session.execute(text(query), {
                "placeholder_status_id": 0
            }).fetchall()
            db.session.rollback()

            lista_processos = [processo[0] for processo in query]
            del query

            atualizar_requests_session_tokenJWT()

            lista_dados = list()
            for processo in lista_processos:
                try:
                    nro_processo = int(processo)
                except Exception as e:
                    logging.error(f"Não foi possível converter o processo para um inteiro; número do processo: {processo}")
                    continue

                response = requisicao_consultar_processo(idUnidade=id_unidade, protocoloProcedimento=nro_processo, SinRetornarUnidadesProcedimentoAberto="S")
                response = response.json()
                if response.get("status") != "success":
                    lista_dados.append({"Nro. Processo": str(nro_processo), "Status": "Não foi possível consultar."})
                    continue
                if not response.get("data").get("UnidadesProcedimentoAberto"):
                    lista_dados.append({"Nro. Processo": str(nro_processo), "Status": "Não aberto SUPLIC/SEDUC."})
        
            df_saida = pd.DataFrame(lista_dados)
            df_saida.to_excel(CAMINHO_SAIDA, index=False, engine='openpyxl')
            logging.info(f"Planilha gerada em {CAMINHO_SAIDA} com {len(df_saida)} linhas.")

        except Exception as e:
            logging.error("Erro no script. Erro: %s", e)
