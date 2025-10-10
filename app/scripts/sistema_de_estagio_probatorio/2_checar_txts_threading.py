# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import time
from queue import Queue, Empty
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from selenium.webdriver.common.by import By
from dotenv import load_dotenv
from selenium import webdriver
from openpyxl import load_workbook
import pyodbc
import threading

# Imports locais
from app.config.config import create_context
from app.utils.encode_utils import decode
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, send_keys

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":

    arquivo = r"C:\Users\02379883130\Downloads\Arquivo simples SGDP.xlsx"
    planilha = "ARQUIVO TXT"
    col_vinculo_excel = 1
    col_cpf_coordenador_excel = 2
    col_cpf_gestor_1_excel = 3
    col_cpf_gestor_2_excel = 4
    col_cpf_gestor_3_excel = 5

    col_vinculo_pandas = col_vinculo_excel - 1
    col_cpf_coordenador_pandas = col_cpf_coordenador_excel - 1
    col_cpf_gestor_1_pandas = col_cpf_gestor_1_excel - 1
    col_cpf_gestor_2_pandas = col_cpf_gestor_2_excel - 1
    col_cpf_gestor_3_pandas = col_cpf_gestor_3_excel - 1


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def enviar_txts(username: str, password: str, rows: list, result_queue: Queue):

    def navegar_para_professores_probatório():

        # Abre o navegador e acessa o sistema Expresso
        driver = iniciar_chrome()
        realizar_login_with_credentials(driver, username, password)
        click(driver, (By.XPATH, '//*[text()="PAV"]'))
        click(driver, (By.XPATH, '//*[text()="Use-o!"]'))

        
        while not driver.find_elements(By.CSS_SELECTOR, "[title='Próximo']"):

            # Muda o perfil para gestor do probatório
            driver.execute_script("principal.carreguePost('/Principal/InicioLogin?codigoPerfil=824')")
            time.sleep(2)

            # Clica em Cadastros > Professores Probatório
            driver.execute_script("principal.selecionarItemMenu(this,'/ProfessorProbatorio')")
            time.sleep(2)

            # Clica em Filtrar
            driver.execute_script("filtroListagem.clickFiltrar()")
            time.sleep(2)

        # Seleciona o formulário NÃO INICIADO
        click(driver, (By.CSS_SELECTOR, "[title='Próximo']"))
        click(driver, (By.XPATH, '//*[text()="NÃO INICIADO"]'))

        return driver
    
    # Inicia o navegador e navega para a página de Professores Probatório
    driver = navegar_para_professores_probatório()

    # Lista todos os arquivos em tmp/Sistema de Estágio Probatório
    for row in rows:

        sucesso = False

        while not sucesso:

            try:

                # Clica em Importar arquivo *.txt
                click(driver, (By.CSS_SELECTOR, "[title='Importar Arquivo *.txt']"))

                # Envia o arquivo para o input
                dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../tmp/Sistema de Estágio Probatório"))
                send_keys(driver, (By.NAME, "arquivos"), f"{dir}/{row.vinculo}.txt", check_value=False)

                time.sleep(1)

                # Clica em Importar
                click(driver, (By.CSS_SELECTOR, "[title='Importar']"))

                # Espera a notificação ser exibida
                while not driver.find_elements(By.CSS_SELECTOR, "[data-notify-html]"):
                    time.sleep(0.5)

                # Aguarda Sucesso ou Erro aparecer na mensagem de notificação
                while not "Sucesso" in driver.find_element(By.CSS_SELECTOR, "[data-notify-html]").text and not "Erro" in driver.find_element(By.CSS_SELECTOR, "[data-notify-html]").text:
                    time.sleep(0.5)

                # Pega a mensagem de notificação
                resposta = driver.find_element(By.CSS_SELECTOR, "[data-notify-html]").text

                # Clica na notificação para fechar
                driver.find_element(By.CSS_SELECTOR, "[data-notify-html]").click()

                # Aguarda a notificação ser fechada
                driver.implicitly_wait(0)
                while driver.find_elements(By.CSS_SELECTOR, "[data-notify-html]"):
                    time.sleep(0.5)
                driver.implicitly_wait(5)

                # Envia o resultado para a fila
                resultado = {'resposta': resposta, 'vinculo': row.vinculo}
                result_queue.put(resultado)
                sucesso = True

                if "Favor informar o arquivo" in resposta or "inconsistências" in resposta or "query" in resposta:
                    sucesso = False

                # Se houver erro, clica em Cancelar
                if "Erro" in resposta:
                    driver.execute_script("telaEdicao.tratarTelaEdicaoImportacao(false)")
                    time.sleep(1)

            except:
                pass

            finally:
                
                # Reinicia o navegador
                try:
                    driver.quit()
                except:
                    pass
                driver = navegar_para_professores_probatório()



def result_writer(queue, connection_string):
    # Cria uma lista para armazenar os resultados
    results = []

    # Conecta com o banco de dados
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        try:
            # Pega o resultado da fila
            result = queue.get(timeout=0.5)
            
            # Fim da execução
            if result == "DONE":
                break
                
            # Preenche a resposta no banco
            cursor.execute("UPDATE tb SET resposta_pav = ? WHERE vinculo = ?", result['resposta'], result['vinculo'])
            conn.commit()
            
        except Empty:
            # Continua tentando buscar resultados
            continue

if __name__ == "__main__":
    # Conexão com o banco de dados
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\Enzo\Leya\Estágio Probatório\Probatório 10-2025.accdb"
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    rows = cursor.execute("SELECT * FROM tb WHERE resposta_pav IS NULL or resposta_pav LIKE '%query%'").fetchall()

    # Divide a lista em pedaços
    chunk_size = len(rows) // 10
    chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]

    # Cria thread para escrever os resultados
    result_queue = Queue()
    writer_thread = threading.Thread(target=result_writer, args=(result_queue, connection_string))
    writer_thread.start()

    # Cria e inicia as threads para enviar os arquivos
    threads = []
    for chunk in chunks:
        t = threading.Thread(target=enviar_txts, args=(os.getenv("USUARIO_PROBATORIO"), os.getenv("SENHA_PROBATORIO"), chunk, result_queue))
        threads.append(t)
        t.start()

    # Espera todas as threads terminarem
    for t in threads:
        t.join()
        
    # Envia uma mensagem para a thread de escrita para terminar
    result_queue.put("DONE")
    writer_thread.join()