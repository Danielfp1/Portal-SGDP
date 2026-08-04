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
from flask import has_app_context
from selenium import webdriver
from datetime import datetime

# Imports locais
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.rhnet_utils import acessar_rhnet, buscar_dados_ferias
from app.utils.multiprocessing_utils import split_ordered_data, kill_process_tree
from app.utils.db_utils import set_ultima_atualizacao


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

    def _buscar_registros_db():

        # Traz os dados do banco
        rows = db.session.execute(text("""
            SELECT
                vinculo.ID,
                vinculo.VINCULO,
                servidor.CPF,
                MAX(ferias.atualizado_em) AS atualizado_em
            FROM 
                SGDP_VINCULOS vinculo
            JOIN 
                SGDP_SERVIDORES servidor ON servidor.ID = vinculo.SERVIDOR_ID
            LEFT JOIN 
                SGDP_FERIAS ferias ON ferias.VINCULO_ID = vinculo.ID 
            WHERE 
                vinculo.VINCULO IS NOT NULL
                AND (vinculo.DATA_FIM > :data_atual OR vinculo.DATA_FIM IS NULL)
                AND (ferias.ATUALIZADO_EM IS NULL OR ferias.ATUALIZADO_EM < :dia_anterior)
            GROUP BY
                vinculo.ID, 
                vinculo.VINCULO, 
                servidor.CPF
            ORDER BY 
                atualizado_em ASC
            """),
            {"data_atual": datetime.now().date(), "dia_anterior": datetime.now().date() - pd.Timedelta(days=7)}
            ).fetchall()

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for row in rows:
            list.append({"vinculo_id": row[0], "vinculo": row[1], "cpf": row[2], "atualizado_em": row[3]})

        # Retorna a lista de dados dividida
        return split_ordered_data(list, num_processos)

    # Verifica se a aplicação está rodando com contexto ou se está sendo executada diretamente
    if not has_app_context():

        from app.config.config import create_context
        
        app = create_context()
        with app.app_context():
            return _buscar_registros_db()

    else:
        return _buscar_registros_db()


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
                    existe_gozo.inicio_gozo = formatar_data(gozo.get("data_de_inicio_gozo"))
                    existe_gozo.fim_gozo = formatar_data(gozo.get("data_de_termino_gozo"))  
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
    # Cria o contexto do app para acessar o banco de dados
    from app.config.config import create_context
    app = create_context()
    
    with app.app_context():
        # Continua buscando dados indefinidamente
        while True:
            try:
                # Pega o último resultado da fila
                result = result_queue.get(timeout=60)

                # Atualiza os dados do banco
                atualizar_db(result)
                
            except Empty:
                # O timeout de 60 segundos estourou, o que significa que acabou o trabalho.
                logging.info("Fila vazia (timeout). Encerrando o processo de escrita.")
                return
                
            except Exception as e:
                # A MÁGICA ACONTECE AQUI:
                # Se o banco de dados der erro, cair a conexão, ou faltar um dado, 
                # o erro será printado no terminal e o processo NÃO vai morrer.
                logging.error(f"Erro crítico no result_writer ao gravar no banco: {e}")
                
                # O 'continue' faz com que ele ignore o erro desse registro específico 
                # e volte para o início do 'while' para tentar pegar o próximo item da fila.
                continue
            
def buscar_ferias():
    """
    Encapsula o fluxo de extração de dados e multiprocessamento, para possibilidade de import.
    """
    # Traz os registros do banco
    logging.info("Carregando dados de vínculos ativos para a busca de ferias.")
    chunks = buscar_registros_db()
    
    logging.info("Iniciando processo de atualização.")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info("Iniciando busca de ferias.")
    not_finished = True
    while not_finished:
        
        # Inicia os processos para buscar os afastamentos
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_periodos, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Aguarda os processos finalizarem ou o tempo limite
        for p in processes:
            p.join(timeout=6 * 3600)  # 6 hours in seconds 
    
        # Limpa os recursos dos processos que não finalizaram
        not_finished = False
        for p in processes:
            if p.is_alive():
                not_finished = True
                kill_process_tree(p.pid)
        
    logging.info("Atualização de ferias finalizada.")
    writer_process.join()
    set_ultima_atualizacao("SGDP_FERIAS")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
   
    buscar_ferias()