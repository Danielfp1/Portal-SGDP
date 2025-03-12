# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import time
from multiprocessing import Queue, Process
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import re
from playwright.sync_api import Playwright, sync_playwright, expect, Page
import openpyxl
import pandas as pd
from datetime import datetime
from queue import Empty
import pyodbc

# Imports locais
from app.utils.rhnet_utils import acessar_rhnet

from app.utils.multiprocessing_utils import criar_threads, criar_processos
from app.config.config import create_context
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.config.socketio import socketio
from app.utils.selenium_utils import alert_is_present, click, select_option, send_keys, clear, iniciar_chrome, switch_to_frame, click_on_invisible_element, get_table_data, wait_for_staleness_or_timeout
from app.utils.expresso_utils import realizar_login
from selenium.webdriver.support.ui import Select

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


# Função para abrir uma página
def consultar_cpfs(rows, queue):

    with iniciar_chrome() as driver:
        realizar_login(driver)
        acessar_rhnet(driver)

        for row in rows:

            while True:

                try:

                    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
                    cpf_field = driver.find_element(By.NAME, "CPF")
                    send_keys(driver, (By.NAME, "CPF"), row.cpf)
                    click(driver, (By.NAME, 'Consultar'))
                    wait_for_staleness_or_timeout(driver, element=cpf_field)

                    if alert_is_present(driver):
                        queue.put({"cpf": row.cpf, "identificador": driver.switch_to.alert.text})
                        driver.switch_to.alert.accept()
                        break

                    ocorrencia_encontrada = False
                    element = driver.find_element(By.NAME, "CPF")

                    # Busca a ocorrência no vínculo
                    select_options = [option.text for option in Select(driver.find_element(By.NAME, "codVinculo")).options if option.text]
                    for i in reversed(range(len(select_options))):

                        if not select_options[i]:
                            continue

                        cpf_field = driver.find_element(By.NAME, "CPF")
                        select_option(driver, (By.NAME, "codVinculo"), select_options[i])
                        click(driver, (By.NAME, 'Consultar'))
                        wait_for_staleness_or_timeout(driver, element=cpf_field)
                        table = driver.find_element(By.CLASS_NAME, "gridRh")
                        send_keys(driver, (By.NAME, "filtroGridRh"), row.identificador)
                        wait_for_staleness_or_timeout(driver, element=element)
                        table = driver.find_element(By.XPATH, "/html/body/form/center/div/div[2]/div/div[2]/table/tbody")
                        trs = table.find_elements(By.TAG_NAME, "tr")
                        for tr in trs:
                            tds = tr.find_elements(By.TAG_NAME, "td")

                            # Verificação da quantidade de colunas
                            if tr.text == 'Nenhum registro encontrado.':
                                continue

                            # Verificação do identificador
                            if not row.identificador in tds[1].text:
                                continue

                            ocorrencia_encontrada = True

                            # Verificação da ocorrência
                            if tds[2].text != '100412':
                                queue.put({"cpf": row.cpf, "resposta_do_sistema": "Erro no tipo de ocorrência encontrada."})
                                break

                            # Verifica se está invalidada
                            if tds[8].text != '-' or tds[9].text != '':
                                queue.put({"cpf": row.cpf, "resposta_do_sistema": "Ocorrência já está invalidada."})
                                break

                            # Verificação da data de término
                            if tds[7].text == '28/02/2025':
                                queue.put({"cpf": row.cpf, "resposta_do_sistema": "Data de término já está correta."})
                                break

                            # Altera a data de término
                            tds[0].find_element(By.TAG_NAME, "input").click()
                            click(driver, (By.NAME, 'Alterar'))
                            driver.switch_to.window(driver.window_handles[-1])
                            send_keys(driver, (By.NAME, "diaFimPagamento"), "28")
                            send_keys(driver, (By.NAME, "mesFimPagamento"), "02")
                            send_keys(driver, (By.NAME, "anoFimPagamento"), "2025")
                            click(driver, (By.NAME, 'OK'))
                            while not alert_is_present(driver):
                                time.sleep(1)
                            queue.put({"cpf": row.cpf, "resposta_do_sistema": driver.switch_to.alert.text})
                            driver.switch_to.alert.accept()
                            driver.switch_to.window(driver.window_handles[0])
                            switch_to_frame(driver, (By.NAME, "principal"))
                            break

                        if ocorrencia_encontrada:
                            break

                    if not ocorrencia_encontrada:
                        queue.put({"cpf": row.cpf, "resposta_do_sistema": "Ocorrência não encontrada."}) 
                        continue

                    break

                except Exception as e:

                    print(e)

                    if alert_is_present(driver):
                        queue.put({"cpf": row.cpf, "resposta_do_sistema": driver.switch_to.alert.text})
                        driver.switch_to.alert.accept()
                        break


                    acessar_rhnet(driver)




def result_writer(queue, connection_string):

    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        try:
            result = queue.get(timeout=0.25)
            
            if result == "DONE":
                break
                
            cursor.execute(f"""UPDATE 
                            tb 
                        SET 
                            resposta_do_sistema = '{result.get("resposta_do_sistema")}'
                        WHERE 
                            cpf = '{result.get("cpf")}'""")
            conn.commit()

        except Empty:
            continue


if __name__ == '__main__':

    app = create_context()
    with app.app_context():

        # Conexão com o banco de dados
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\02379883130\Desktop\Portal-SGDP\app\scripts\playwright_test\verificacao_rhnet.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        rows = cursor.execute(f"""SELECT * FROM tb WHERE resposta_do_sistema IS NULL""").fetchall()

        # Divide a lista em pedaços
        chunk_size = len(rows) // 3
        chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]

        # Cria o processo para escrever os resultados
        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue, connection_string))
        writer_process.start()

        # Cria processos para abrir as páginas
        processes = []
        for chunk in chunks:
            p = Process(target=consultar_cpfs, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Espera todos os processos terminarem
        for p in processes:
            p.join()
            
        # Envia uma mensagem para o processo de escrita para terminar
        result_queue.put("DONE")
        writer_process.join()