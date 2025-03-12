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
from app.utils.multiprocessing_utils import criar_threads, criar_processos
from app.config.config import create_context

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


# Função para abrir uma página
def consultar_cpfs(rows, queue):
    with sync_playwright() as playwright:

        # Configura o navegador
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Configura o listener de diálogo - moving this before any page operations
        dialog_listener = None
        def handle_dialog(dialog):
            nonlocal dialog_listener
            dialog_listener = dialog
        page.on("dialog", handle_dialog)

        # Faz login no portal
        page.goto("https://portal.go.gov.br/cas/login?TARGET=https%3A%2F%2Fportal.go.gov.br%2Fpas-acesso-app%2Fapp%2F#/apps")
        page.get_by_role("textbox", name="Usuário ou CPF").fill(os.getenv("usuario_Expresso"))
        page.get_by_role("textbox", name="Senha").fill(os.getenv("senha_Expresso"))
        page.get_by_role("button", name=" Entrar").click()
        page.get_by_role("button", name="Pular").click()
        page.get_by_role("link", name=" RHNet Sistema de Recursos").click()


        for row in rows:

            try:

                # Flag para verificar se houve ou não ocorrências
                encontrou = False

                # Navega para a página de consulta de ocorrências
                page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Cadastro").click()
                page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consulta Ocorrências").click()
                page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox").fill(row.cpf)
                page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()
                page.wait_for_load_state("networkidle")

                # Verifica se houve um alerta
                if dialog_listener:
                    message = dialog_listener.message
                    dialog_listener.accept()
                    queue.put({"cpf": row.cpf, "identificador": message})
                    dialog_listener = None
                    continue

                # Passa entre os vínculos
                options = page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"] option")
                count = options.count()
                vinculos = []
                for i in range(count - 1, 0, -1):

                    # Seleciona a opção de vínculo
                    if not page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"]").is_disabled():
                        option = options.nth(i)
                        vinculo = option.get_attribute("value")
                        page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"]").select_option(vinculo)
                        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("cell", name="Todas Consultar").get_by_role("button").click()
                        page.wait_for_load_state("networkidle")

                    # Busca a data de término do vínculo na tabela de ocorrências. Não é preciso se preocupar com ocorrências de exclusão de funções comissionadas, pois se trata de contratos temporários.
                    tabelaOcorrencias = page.locator("frame[name=\"principal\"]").content_frame.locator("[class=\"gridRh\"] tbody")\
                        .evaluate('table => Array.from(table.rows).map(row => Array.from(row.cells).map(cell => cell.innerText))')
                    rubricas = [data for data in tabelaOcorrencias if "100412" in data[2] and "01/02/2025" in data[6]]
                    if rubricas:
                        rubrica = rubricas[-1]
                        encontrou = True
                        queue.put({"cpf": row.cpf, "identificador": rubrica[1], "rubrica": rubrica[2], "tipo_de_ocorrencia": rubrica[3], "grupo_de_ocorrencia": rubrica[4], "data_da_transacao": rubrica[5], "data_de_inicio": rubrica[6], "data_de_termino": rubrica[7], "data_de_invalidacao": rubrica[8], "dados_da_invalidacao": rubrica[9]})
                        break

                if not rubricas:
                    queue.put({"cpf": row.cpf, "identificador": "Nenhuma ocorrência encontrada"})

            except Exception as e:

                # Coloca mensagem de erro na fila
                queue.put({"cpf": row.cpf, "identificador": "Erro ao consultar ocorrências"})

                # Faz login no portal
                page.goto("https://portal.go.gov.br/cas/login?TARGET=https%3A%2F%2Fportal.go.gov.br%2Fpas-acesso-app%2Fapp%2F#/apps")
                page.get_by_role("link", name=" RHNet Sistema de Recursos").click()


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
                            identificador = '{result.get("identificador")}',
                            rubrica = '{result.get("rubrica")}',
                            tipo_de_ocorrencia = '{result.get("tipo_de_ocorrencia")}',
                            grupo_de_ocorrencia = '{result.get("grupo_de_ocorrencia")}',
                            data_da_transacao = '{result.get("data_da_transacao")}',
                            data_de_inicio = '{result.get("data_de_inicio")}',
                            data_de_termino = '{result.get("data_de_termino")}',
                            data_de_invalidacao = '{result.get("data_de_invalidacao")}',
                            dados_da_invalidacao = '{result.get("dados_da_invalidacao")}'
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
        rows = cursor.execute(f"""SELECT cpf FROM tb WHERE identificador IS NULL OR identificador = 'Erro ao consultar ocorrências'""").fetchall()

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
            p = Process(target=consultar_cpfs, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Espera todos os processos terminarem
        for p in processes:
            p.join()
            
        # Envia uma mensagem para o processo de escrita para terminar
        result_queue.put("DONE")
        writer_process.join()