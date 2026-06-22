# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) 

from app.models.base.Ferias import Ferias
from app.config.db import db
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from sqlalchemy import text
from selenium import webdriver
from datetime import datetime

# Imports de terceiros
from sqlalchemy import text
# pyodbc não é mais necessário diretamente aqui se o SQLAlchemy já cuida da conexão

# Imports locais
from app.config.config import create_context
from app.models.base.Ocorrencia import Ocorrencia
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.rhnet_utils import acessar_rhnet, buscar_dados_ferias
from app.utils.multiprocessing_utils import split_ordered_data

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 5

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

# Função auxiliar para converter o formato da data
def formatar_data(data_str):
    if not data_str:
        return None  # Retorna None se a data estiver vazia ou não existir
    
    # Converte de dd/mm/yyyy para o objeto datetime e depois para yyyy-mm-dd
    return datetime.strptime(data_str, "%d/%m/%Y").strftime("%Y-%m-%d")

def buscar_registros_db():
    """
    Traz os registros do banco.
    """
    global num_processos

    resultado = db.session.execute(text("""
    SELECT
        SGDP_VINCULOS.ID,
        SGDP_VINCULOS.VINCULO,
        SGDP_SERVIDORES.CPF
    FROM SGDP_VINCULOS
    JOIN SGDP_SERVIDORES ON SGDP_SERVIDORES.ID = SGDP_VINCULOS.SERVIDOR_ID
    LEFT JOIN SGDP_FERIAS ON SGDP_FERIAS.VINCULO_ID = SGDP_VINCULOS.ID 
    WHERE SGDP_VINCULOS.VINCULO IS NOT NULL
    AND SGDP_FERIAS.ID IS NULL
    """))

    rows = resultado.fetchall()

    list_data = [
        {"vinculo_id": row[0], "vinculo": row[1], "cpf": row[2]}
        for row in rows
    ]

    return split_ordered_data(list_data, num_processos)


def iniciar_driver():
    login_sucesso = False
    while not login_sucesso:
        try: 
            driver = iniciar_chrome()
            realizar_login_portal_antigo(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
            login_sucesso = True
        except Exception as e:
            logging.error(f"Erro ao acessar o sistema: {e}")
            continue
    return driver


def finalizar_driver():
    try:
        webdriver.quit()
    except Exception as e:
        pass
    finally:
        driver = None
    return driver


def buscar_periodos(rows: list, result_queue) -> None:
    driver = None
    for row in rows:
        tentativas = 0
        while True:
            try:
                if not driver:
                    driver = iniciar_driver()

                periodos = buscar_dados_ferias(driver, row.get("cpf"), row.get("vinculo"))
                result_queue.put({"vinculo_id": row.get("vinculo_id"), "periodos": periodos})
                break
            except Exception as e:
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"vinculo_id": row.get("vinculo_id"), "ocorrencias_rhnet": []})
                    break

                try:
                    if len(driver.window_handles) > 1:
                        driver.switch_to.window(driver.window_handles[1])
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])
                    acessar_rhnet(driver, portal="Goiás")
                except Exception as e:
                    driver = finalizar_driver()


def atualizar_db(result):
    """
    Atualiza os registros no banco de dados usando db.session (SQL Server).
    """
    vinculo_id = result.get("vinculo_id")
    periodos = result.get("periodos", [])

    try:
        
        for periodo in periodos:
            periodo.pop("observacao", None)  # Remove a chave "observacao" se existir
            for gozo in periodo.get("gozos", []):
                existe_gozo = db.session.query(Ferias).filter_by(inicio_gozo=formatar_data(gozo.get("data_de_inicio_gozo")), vinculo_id=vinculo_id).first()
                
                if existe_gozo:
                    # Atualiza o registro existente
                    existe_gozo.inicio_aquisitivo = formatar_data(periodo.get("data_de_inicio"))
                    existe_gozo.fim_aquisitivo = formatar_data(periodo.get("data_de_termino"))
                    existe_gozo.parcela = periodo.get("numero_de_parcelas")
                    existe_gozo.atualizado_em = datetime.now()
                    
                else:
                    # Cria um novo registro
                    ferias = Ferias(
                        vinculo_id=vinculo_id,
                        inicio_aquisitivo=formatar_data(periodo.get("data_de_inicio")),
                        fim_aquisitivo=formatar_data(periodo.get("data_de_termino")),
                        inicio_gozo=formatar_data(gozo.get("data_de_inicio_gozo")),
                        fim_gozo=formatar_data(gozo.get("data_de_termino_gozo")),
                        parcela=periodo.get("numero_de_parcelas")
                    )
                    
                    db.session.add(ferias)
        # Comita todas as alterações com sucesso
        db.session.commit()

    except Exception as e:
        # Em caso de erro, desfaz tudo o que foi feito na transação corrente
        db.session.rollback()

def result_writer(result_queue):
    """
    Processo dedicado a escrever no banco de dados dentro do contexto do App.
    """
    # Criamos o contexto do app diretamente dentro do processo filho
    app = create_context()
    
    # Agora ativamos o contexto normalmente
    with app.app_context():
        try:
            while True:
                try:
                    result = result_queue.get()
                    
                    if result == "DONE":
                        return
        
                    # Atualiza os dados do banco usando SQLAlchemy
                    atualizar_db(result)
                    
                except Empty:
                    time.sleep(1)
                    continue
        finally:
            # Remove a sessão ao finalizar o processo
            db.session.remove()


if __name__ == "__main__":

    # Cria o contexto do app principal apenas para buscar os registros iniciais
    app = create_context()

    with app.app_context():
        # Traz os registros do banco
        # chunks = pd.read_excel(r"C:\Users\04252235154\Downloads\Servidores_Excluir.xlsx")
        chunks = buscar_registros_db()
    
        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue,))
        writer_process.start()
        
        # Inicia o restante dos processos que extraem os dados do RHNet
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_periodos, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        for p in processes:
            p.join()
            
        # Envia sinal de finalização
        result_queue.put("DONE")
        writer_process.join()