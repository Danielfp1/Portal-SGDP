# Imports padrões
import os
import sys
import time
from multiprocessing import Queue, Process
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from selenium import webdriver
from selenium.webdriver.common.by import By
import time
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
import os
from dotenv import load_dotenv
import pyodbc
from multiprocessing import Process, Queue
from queue import Empty
import pandas as pd
from app.utils.selenium_utils import iniciar_chrome, find, click, send_keys, clear, switch_to_frame, select_option
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
data_agora = datetime.now()
date_format = f"%d/%m/%Y"

load_dotenv()

def buscar_rh_todos_vinculos (dados, queue):
    browser = webdriver.Chrome()
    browser.get("https://aplicacoes.expresso.go.gov.br/")
    browser.minimize_window()
    browser.implicitly_wait(10)

    browser.find_element(By.NAME, "usernameUserInput").send_keys(os.getenv('ACESSO_RHNET'))
    browser.find_element(By.NAME,"password").send_keys(os.getenv('SENHA_RHNET'))
    browser.find_element(By.XPATH,"//*[@id='loginForm']/button").click()
    wait = WebDriverWait(browser, 30)

    for i in range(1, 101):
        div = browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").text

        if "RHNet" in div:
            browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").click()
            break

    browser.switch_to.frame("principal")
    browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    for dado in dados:
        try:
            browser.implicitly_wait(1)
            browser.find_element(By.NAME,"Cancelar").click()
            browser.implicitly_wait(10)
        except:
            pass
        for i in range(0, 3):
            try:
                browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").clear()
                break
            except:
                time.sleep(.2)
                continue
        browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").send_keys(dado.cpf)
        browser.find_element(By.XPATH,"//input[@value='Consultar CPF']").click()
        colunas = ["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"]
        df_afastamentos = pd.DataFrame(columns=colunas)
        time.sleep(.5)
        if alert_is_present(browser):
            browser.switch_to.alert.accept()
            queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos}) 
            df_afastamentos = df_afastamentos.drop(df_afastamentos.index)
            continue
        selectElement = wait.until(EC.presence_of_element_located((By.NAME,"codVinculo")))
        colunas = ["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"]
        df_afastamentos = pd.DataFrame(columns=colunas)
        lista_vinculos = selectElement.find_elements(By.TAG_NAME,"option")
        valores = [option.get_attribute("value") for option in lista_vinculos]
        for vinculo in valores:
            if vinculo == '': continue
            selectElement = wait.until(EC.presence_of_element_located((By.NAME,"codVinculo")))
            Select(selectElement).select_by_value(vinculo)
            btn_consulta = wait.until(EC.presence_of_element_located((By.XPATH,"//input[@value='Consultar']")))
            browser.find_element(By.XPATH,"//input[@value='Consultar']").click()
            filtro_element = wait.until(EC.presence_of_element_located((By.NAME, 'filtroGridRh'))) 
            send_keys(browser,(By.NAME, 'filtroGridRh'), 'Afastamento')
            tabel = wait.until(EC.visibility_of_element_located((By.XPATH, "/html/body/form/center/div/div[2]/div/div[2]/table")))
            for i in range(0, 3):
                try:
                    tabela = browser.find_element(By.XPATH,"/html/body/form/center/div/div[2]/div/div[2]/table")
                    break
                except:
                    time.sleep(.2)
                    continue
            for i in range(0, 3):
                try:
                    linhas = tabela.find_elements(By.TAG_NAME, "tr")
                    break
                except:
                    time.sleep(.2)
                    continue
            for linha in linhas:
                browser.implicitly_wait(1)
                try:
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                except:
                    continue
                browser.implicitly_wait(10)
                if len(colunas) == 10 and colunas[4].text == "Afastamento":
                    data_ini = datetime.strptime(colunas[6].text, "%d/%m/%Y")
                    data_fim = datetime.strptime(colunas[7].text, "%d/%m/%Y") if colunas[7].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                    data_invalidado = datetime.strptime(colunas[8].text, "%d/%m/%Y") if colunas[8].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                    nova_linha = pd.DataFrame([{"cpf": dado.cpf, "vinculo": vinculo, "ocorrencia": colunas[3].text, "inicio": data_ini, "fim": data_fim, "invalidado": data_invalidado}])
                    if df_afastamentos.empty:
                        df_afastamentos = nova_linha
                    elif not nova_linha.empty:
                        df_afastamentos = pd.concat([df_afastamentos, nova_linha], ignore_index=True)
            clear(browser,(By.NAME, 'filtroGridRh'))
            queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos}) 
            df_afastamentos = df_afastamentos.drop(df_afastamentos.index)  # Remove todas as linhas

        browser.find_element(By.XPATH,"//input[@value='Cancelar']").click()
    browser.quit()

def buscar_rh_vinculo_definido (dados, queue):
    # Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # Headless mode
    chrome_options.add_argument("--disable-gpu")  # For better performance
    chrome_options.add_argument("--no-sandbox")  # Prevent sandboxing issues
    chrome_options.add_argument("--disable-dev-shm-usage")  # Prevent shared memory issues
    browser = webdriver.Chrome(service=Service(os.getenv("CHROMEDRIVERPATH")), options=chrome_options)
    # browser = iniciar_chrome()
    browser.get("https://aplicacoes.expresso.go.gov.br/")
    # browser.minimize_window()
    browser.implicitly_wait(10)

    browser.find_element(By.NAME, "usernameUserInput").send_keys(os.getenv('ACESSO_RHNET'))
    browser.find_element(By.NAME,"password").send_keys(os.getenv('SENHA_RHNET'))
    browser.find_element(By.XPATH,"//*[@id='loginForm']/button").click()
    wait = WebDriverWait(browser, 30)

    for i in range(1, 101):
        div = browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").text

        if "RHNet" in div:
            browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").click()
            break

    browser.switch_to.frame("principal")
    browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    for dado in dados:
        sucesso = False
        while not sucesso:
            try:
                try:
                    browser.implicitly_wait(1)
                    browser.find_element(By.NAME,"Cancelar").click()
                    browser.implicitly_wait(10)
                except:
                    pass

                browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").clear()
                browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").send_keys(dado.cpf)
                browser.find_element(By.XPATH,"//input[@value='Consultar CPF']").click()
                colunas = ["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"]
                df_afastamentos = pd.DataFrame(columns=colunas)
                time.sleep(.5)
                if alert_is_present(browser):
                    browser.switch_to.alert.accept()
                    queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos}) 
                    df_afastamentos = df_afastamentos.drop(df_afastamentos.index)
                    continue
                selectElement = wait.until(EC.presence_of_element_located((By.NAME,"codVinculo")))
                colunas = ["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"]
                df_afastamentos = pd.DataFrame(columns=colunas)
                selectElement = wait.until(EC.presence_of_element_located((By.NAME,"codVinculo")))
                #verificar se o elemento está disabled
                if selectElement.get_attribute("disabled") == "true":
                    #get value do select
                    if not selectElement.get_attribute("value") == dado.vinculo:
                        continue
                else:    
                    Select(selectElement).select_by_value(dado.vinculo)
                    btn_consulta = wait.until(EC.presence_of_element_located((By.XPATH,"//input[@value='Consultar']")))
                    browser.find_element(By.XPATH,"//input[@value='Consultar']").click()
                filtro_element = wait.until(EC.presence_of_element_located((By.NAME, 'filtroGridRh'))) 
                send_keys(browser,(By.NAME, 'filtroGridRh'), 'Afastamento')
                tabel = wait.until(EC.presence_of_element_located((By.XPATH,"/html/body/form/center/div/div[2]/div/div[2]/table"))) 
                tabela = browser.find_element(By.XPATH,"/html/body/form/center/div/div[2]/div/div[2]/table")
                presenca_linhas = wait.until(EC.presence_of_element_located((By.TAG_NAME, "tr")))
                linhas = tabela.find_elements(By.TAG_NAME, "tr")
                for linha in linhas:
                    browser.implicitly_wait(1)
                    try:
                        colunas = linha.find_elements(By.TAG_NAME, "td")
                    except:
                        continue
                    browser.implicitly_wait(10)
                    if len(colunas) == 10 and colunas[4].text == "Afastamento":
                        data_ini = datetime.strptime(colunas[6].text, "%d/%m/%Y")
                        data_fim = datetime.strptime(colunas[7].text, "%d/%m/%Y") if colunas[7].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                        data_invalidado = datetime.strptime(colunas[8].text, "%d/%m/%Y") if colunas[8].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                        nova_linha = pd.DataFrame([{"cpf": dado.cpf, "vinculo": dado.vinculo, "ocorrencia": colunas[3].text, "inicio": data_ini, "fim": data_fim, "invalidado": data_invalidado}])
                        if df_afastamentos.empty:
                            df_afastamentos = nova_linha
                        elif not nova_linha.empty:
                            df_afastamentos = pd.concat([df_afastamentos, nova_linha], ignore_index=True)
                clear(browser,(By.NAME, 'filtroGridRh'))
                queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos}) 
                df_afastamentos = df_afastamentos.drop(df_afastamentos.index)  # Remove todas as linhas
                browser.find_element(By.XPATH,"//input[@value='Cancelar']").click()
                sucesso = True
            except:
                browser.switch_to.default_content()
                browser.switch_to.frame("principal")
                browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, '//*[text()="Consulta Ocorrências"]'))
                
    browser.quit()

def result_writer(queue, connection_string):

    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        try:
            result = queue.get(timeout=0.25)
            if result == "DONE":
                break
            dataframe = result.get("dataframe")
            for index, ocorr in dataframe.iterrows():
                cursor.execute(f"""
                    INSERT INTO ResultadoBuscarAfastamentos 
                        (cpf, vinculo, ocorr, inicio, fim, invalidado) 
                    VALUES
                        ('{ocorr["cpf"]}', '{ocorr["vinculo"]}', '{ocorr["ocorrencia"]}', '{ocorr["inicio"]}', '{ocorr["fim"]}', '{ocorr["invalidado"]}')
                """)


            cursor.execute(f"""UPDATE 
                            BuscarAfastamentos 
                        SET 
                            ok = 'ok'
                        WHERE 
                            cpf = '{result.get("cpf")}'""")
            conn.commit()
        

        except Empty:
            continue

def buscar_rh_multiprocessamento():
    # Conexão com o banco de dados
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    # rows = cursor.execute("SELECT cpf FROM BuscarAfastamentos WHERE ok IS NULL").fetchall()
    rows = cursor.execute("SELECT cpf, vinculo FROM BuscarAfastamentos WHERE ok IS NULL").fetchall()

    # Divide a lista em pedaços
    chunk_size = len(rows) // 10
    chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]

    # Cria o processo para escrever os resultados
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue, connection_string))
    writer_process.start()

    # Cria processos para abrir as páginas
    processes = []
    for chunk in chunks:
        # p = Process(target=buscar_rh_todos_vinculos, args=(chunk, result_queue))
        p = Process(target=buscar_rh_vinculo_definido, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    # Espera todos os processos terminarem
    for p in processes:
        p.join()
        
    # Envia uma mensagem para o processo de escrita para terminar
    result_queue.put("DONE")
    writer_process.join()

def alert_is_present(driver: webdriver) -> bool:
    try:  
        # Tenta acessar o alerta. Se não existir, uma exceção será lançada
        driver.switch_to.alert
        # Retorna True se o alerta estiver presente
        return True
    except:
        # Retorna False se o alerta não estiver presente
        return False
    
buscar_rh_multiprocessamento()