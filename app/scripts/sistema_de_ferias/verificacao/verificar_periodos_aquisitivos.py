# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os períodos aquisitivos e de gozo de férias dos servidores filtrados."""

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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text
import pyodbc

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


def buscar_registros_db():
    """
    Traz os registros do banco.
    """

    global num_processos

    # Conexão com a base de dados temporária
    conn = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\Enzo\Hudson\VERIFICACAO_FERIAS.accdb;")
    cursor = conn.cursor()
    cursor.execute("""SELECT 
                        SERVIDORES.VINCULO_ID,
                        SERVIDORES.VINCULO,
                        SERVIDORES.CPF
                   FROM SERVIDORES
                   LEFT JOIN PERIODOS_AQUISITIVOS ON SERVIDORES.VINCULO_ID = PERIODOS_AQUISITIVOS.VINCULO_ID
                   WHERE PERIODOS_AQUISITIVOS.VINCULO_ID IS NULL;""")
    rows = cursor.fetchall()
    conn.close()

    # Transforma em uma estrutura de dados que pode ser enviada entre processos
    list = []
    for row in rows:
        list.append({"vinculo_id": row[0], "vinculo": row[1], "cpf": row[2]})

    # Retorna a lista de dados dividida
    return split_ordered_data(list, num_processos)


def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """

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


def buscar_periodos(rows: list, result_queue) -> None:
    """
    Função para buscar ocorrências no sistema do RHNet
    """

    # Inicia a variável do driver
    driver = None

    # Percorre a lista de servidores
    for row in rows:

        tentativas = 0
        while True:
                
            try:

                # Inicia o driver do Chrome e realiza o login no sistema
                if not driver:
                    driver = iniciar_driver()

                # Busca os afastamentos do servidor e envia para o banco de dados
                periodos = buscar_dados_ferias(driver, row.get("cpf"), row.get("vinculo"))
                result_queue.put({"vinculo_id": row.get("vinculo_id"), "periodos": periodos})
                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"vinculo_id": row.get("vinculo_id"), "ocorrencias_rhnet": []})
                    break

                # Reinicia o driver para uma nova tentativa
                try:

                    # Verifica se há janelas abertas
                    if len(driver.window_handles) > 1:
                        driver.switch_to.window(driver.window_handles[1])
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])

                    # Tenta acessar o portal novamente
                    acessar_rhnet(driver, portal="Goiás")

                except:
                    driver = finalizar_driver()


def atualizar_db(cursor, result):
    """
    Atualiza os registros no banco de dados.
    """

    # Pega os dados da fila
    vinculo_id = result.get("vinculo_id")
    periodos = result.get("periodos", [])

    try:

        # Insere na base de dados
        for periodo in periodos:

            # Insere o período aquisitivo
            cursor.execute("""INSERT INTO PERIODOS_AQUISITIVOS (VINCULO_ID, DATA_INICIO, DATA_TERMINO, NUMERO_DE_PARCELAS, OBSERVACAO) VALUES (?, ?, ?, ?, ?)""",
                        (vinculo_id, periodo.get("data_de_inicio"), periodo.get("data_de_termino"), periodo.get("numero_de_parcelas"), periodo.get("observacao")))
            periodo_aquisitivo_id = cursor.execute("SELECT @@IDENTITY").fetchone()[0]

            # Insere os períodos de gozo
            for gozo in periodo.get("gozos", []):
                cursor.execute("""INSERT INTO PERIODOS_GOZO (PERIODO, AQUISITIVO_ID, DATA_INICIO, DATA_TERMINO, DIAS_DE_GOZO, STATUS) VALUES (?, ?, ?, ?, ?, ?)""",
                            (gozo.get("periodo_gozo"), periodo_aquisitivo_id, gozo.get("data_de_inicio_gozo"), gozo.get("data_de_termino_gozo"),
                                gozo.get("dias_de_gozo"), gozo.get("status")))

        # Atualiza a base de dados
        cursor.commit()

    except Exception as e:

        # Em caso de erro, faz rollback e insere mensagem de erro no período aquisitivo
        cursor.rollback()
        cursor.execute("""INSERT INTO PERIODOS_AQUISITIVOS (VINCULO_ID, DATA_INICIO, DATA_TERMINO, NUMERO_DE_PARCELAS, OBSERVACAO) VALUES (?, ?, ?, ?, ?)""", (vinculo_id, None, None, None, "Erro ao inserir período aquisitivo: " + str(e)))
        cursor.commit()


def result_writer(result_queue):

    # Cria a conexão
    conn = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\Enzo\Hudson\VERIFICACAO_FERIAS.accdb;")
    cursor = conn.cursor()

    try:

        # Continua buscando dados indefinidamente
        while True:

            try:

                # Pega o último resultado da fila
                result = result_queue.get()
                
                # Finaliza a função após sinal de finalização
                if result == "DONE":
                    return
    
                # Atualiza os dados do banco
                atualizar_db(cursor, result)
                
            except Empty:

                # Continua tentando buscar resultados após exceção quando a aplicação busca uma lista vazia
                time.sleep(1)
                continue

    finally:

        # Fecha a conexão
        conn.close()


if __name__ == "__main__":

    # Traz os registros do banco
    chunks = buscar_registros_db()
    
    # Inicia o processo que se comunica com o banco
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