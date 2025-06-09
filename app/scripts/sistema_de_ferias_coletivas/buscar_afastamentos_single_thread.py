# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.base.Ocorrencia import Ocorrencia
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

driver = None

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_registros_db():
    """
    Traz o registro mais antigo do banco.
    """

    return db.session.execute(text("""
        SELECT 
            vinculo.id, 
            vinculo.vinculo, 
            servidor.cpf, 
            MAX(ocorrencia.atualizado_em) AS atualizado_em
        FROM 
            SGDP_VINCULOS vinculo
        JOIN 
            SGDP_SERVIDORES servidor ON servidor.id = vinculo.servidor_id
        LEFT JOIN 
            SGDP_OCORRENCIAS ocorrencia ON ocorrencia.vinculo_id = vinculo.id
        GROUP BY 
            vinculo.id, 
            vinculo.vinculo, 
            servidor.cpf
        ORDER BY 
            atualizado_em ASC
    """)).first()


def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """

    login_sucesso = False
    while not login_sucesso:

        try: 

            driver = iniciar_chrome()
            realizar_login(driver)
            acessar_rhnet(driver)
            login_sucesso = True

        except Exception as e:
            
            logging.error(f"Erro ao acessar o sistema: {e}")
            continue

    return driver


def finalizar_driver():
    """
    Fecha as janelas abertas e limpar o driver.
    """

    try:
        driver.quit()
    except:
        pass
    finally:
        driver = None

    return driver


def buscar_afastamentos(row):
    """
    Função para tentar buscar as ocorrências de um vínculo no RHNet.
    """

    global driver
    tentativas = 0
    while True:
            
        try:

            # Inicia o driver do Chrome e realiza o login no sistema
            if not driver:
                driver = iniciar_driver()

            # Busca os afastamentos do servidor e envia para o banco de dados
            return buscar_ocorrencias_por_valor(driver, row.cpf, row.vinculo, exception=False)

        except Exception as e:

            tentativas += 1
            logging.error(f"Erro ao buscar ocorrências de: {row.cpf} - {row.vinculo}. Tentativa nº {tentativas}. Erro: {str(e)}")

            if tentativas >= 5:
                return []

            try:
                acessar_rhnet(driver)
            except:
                driver = finalizar_driver(driver)




def atualizar_db(row, ocorrencias_rhnet):
    """
    Atualiza os registros no banco de dados.
    """

    # Busca os registros relacionados ao vínculo no banco
    ocorrencias_db = Ocorrencia.query.filter(Ocorrencia.vinculo_id == row.id).all()

    # Verifica se encontrou algum registro
    if not ocorrencias_rhnet:
        db.session.execute(text("""DELETE FROM SGDP_OCORRENCIAS WHERE vinculo_id = :vinculo_id"""), {"vinculo_id": row.id})               
        db.session.add(Ocorrencia(vinculo_id=row.id, observacao="Não foram encontradas ocorrências para esse registro."))
        db.session.commit()
        return
    
    # Transforma os registros do banco em um dicionário para acesso direto
    ocorrencias_db_dict = {ocorrencia.identificador: ocorrencia for ocorrencia in ocorrencias_db}
    
    # Atualiza os registros encontrados
    for ocorrencia_rhnet in ocorrencias_rhnet:

        # Atualiza o registro no banco se já existir
        if ocorrencia_rhnet["Identificador"] in ocorrencias_db_dict:
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].vinculo_id = row.id
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].rubrica = ocorrencia_rhnet["Rubrica"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].tipo_de_ocorrencia = ocorrencia_rhnet["Tipo_de_Ocorrencia"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].grupo_de_ocorrencia = ocorrencia_rhnet["Grupo_de_Ocorrencia"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_da_transacao = datetime.strptime(ocorrencia_rhnet["Data_da_Transacao"], "%d/%m/%Y")
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_inicio = datetime.strptime(ocorrencia_rhnet["Data_de_Inicio"], "%d/%m/%Y")
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_termino = datetime.strptime(ocorrencia_rhnet["Data_de_Termino"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Termino"] != "-" else None
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_invalidacao = datetime.strptime(ocorrencia_rhnet["Data_de_Invalidacao"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Invalidacao"] != "-" else None
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].dados_da_invalidacao = ocorrencia_rhnet["Dados_da_Invalidacao"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].atualizado_em = datetime.now()
        
        # Cria um novo registro se não existir
        else:
            db.session.add(Ocorrencia(vinculo_id=row.id,
                identificador=int(ocorrencia_rhnet["Identificador"]),
                rubrica=ocorrencia_rhnet["Rubrica"],
                tipo_de_ocorrencia=ocorrencia_rhnet["Tipo_de_Ocorrencia"],
                grupo_de_ocorrencia=ocorrencia_rhnet["Grupo_de_Ocorrencia"],
                data_da_transacao=datetime.strptime(ocorrencia_rhnet["Data_da_Transacao"], "%d/%m/%Y"),
                data_de_inicio=datetime.strptime(ocorrencia_rhnet["Data_de_Inicio"], "%d/%m/%Y"),
                data_de_termino=datetime.strptime(ocorrencia_rhnet["Data_de_Termino"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Termino"] != "-" else None,
                data_de_invalidacao=datetime.strptime(ocorrencia_rhnet["Data_de_Invalidacao"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Invalidacao"] != "-" else None,
                dados_da_invalidacao=ocorrencia_rhnet["Dados_da_Invalidacao"]))

    # Adiciona as ocorrências ao banco de dados
    db.session.commit()

    
if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()

    # Cria o contexto do app
    with app.app_context():

        # Atualiza indefinidamente
        while True:
        
            # Traz os registros do banco
            row = buscar_registros_db()

            # Traz os registros do RHNet
            ocorrencias = buscar_afastamentos(row)

            # Atualiza as divergências no banco
            atualizar_db(row, ocorrencias)