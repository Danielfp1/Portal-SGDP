# Imports padrões
import math
import os
from queue import Empty
import sys
import time
from dotenv import load_dotenv
from pathlib import Path
import pandas as pd
import pyodbc
from datetime import datetime
from multiprocessing import Process, Queue
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor, buscar_vinculos_por_cpf
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import alert_is_present, iniciar_chrome, send_keys

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
load_dotenv()

# Configurações
EXCEL_PATH = r"C:\Users\00943375193\Desktop\AUXILIO_APRIMORAMENTO_EXCLUSAO_ABRIL_2025.xlsx" # Caminho da planilha de exclusão aprimoramento
SHEET_NAME = "Planilha2 (07.04.2025)"
ACCESS_DB = r"C:\Users\00943375193\Desktop\ocorrencias_temp.accdb" # Caminho do BD usado para guardar os logs das alterações feitas no rhnet
USUARIO_RHNET = "06343161171"
SENHA_RHNET = "1072697ass"


def setup_access_database():
    try:
        connection_string = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            f"DBQ={ACCESS_DB};"
        )
        
        # Verifica se o arquivo existe, se não, cria
        if not os.path.exists(ACCESS_DB):
            open(ACCESS_DB, 'a').close()
            print(f"Arquivo {ACCESS_DB} criado com sucesso.")
        
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Verifica se a tabela Ocorrencias existe
        if not cursor.tables(table='Ocorrencias').fetchone():
            cursor.execute("""
                CREATE TABLE Ocorrencias (
                    Identificador TEXT,
                    CPF TEXT,
                    Rubrica TEXT,
                    Tipo_de_Ocorrencia TEXT,
                    Grupo_de_Ocorrencia TEXT,
                    Data_da_Transacao TEXT,
                    Data_de_Inicio TEXT,
                    Data_de_Termino TEXT,
                    Data_de_Invalidacao TEXT,
                    Dados_da_Invalidacao TEXT,
                    Data_Consulta DATETIME
                )
            """)
            print("Tabela Ocorrencias criada com sucesso.")
        else:
            print("Tabela Ocorrencias já existe.")
        
        if not cursor.tables(table='Ocorrencias_conferidas').fetchone():
            cursor.execute("""
                CREATE TABLE Ocorrencias_conferidas (
                    Identificador TEXT,
                    CPF TEXT,
                    Rubrica TEXT,
                    Tipo_de_Ocorrencia TEXT,
                    Grupo_de_Ocorrencia TEXT,
                    Data_da_Transacao TEXT,
                    Data_de_Inicio TEXT,
                    Data_de_Termino TEXT,
                    Data_Consulta DATETIME
                )
            """)
            print("Tabela Ocorrencias conferidas criada com sucesso.")
        else:
            print("Tabela Ocorrencias conferidas já existe.")
        
        if not cursor.tables(table='Erros').fetchone():
            cursor.execute("""
                CREATE TABLE Erros (
                    CPF TEXT,
                    MensagemErro TEXT,
                    DataErro DATETIME
                )
            """)
            print("Tabela Erros criada com sucesso.")
        
        # Verifica se a tabela CPFs existe
        if not cursor.tables(table='CPFs').fetchone():
            cursor.execute("""
                CREATE TABLE CPFs (
                    CPF TEXT,
                    PESQUISADO BIT
                    CONFERIDO BIT
                    CORRETO BIT
                )
            """)
            print("Tabela CPFs criada com sucesso.")

            # Se a tabela foi recém-criada, importar CPFs do Excel
            df = pd.read_excel(EXCEL_PATH, engine='openpyxl')
            if 'CPF' not in df.columns:
                raise Exception("Coluna 'CPF' não encontrada no Excel.")
            
            # Remove duplicados e nulos
            df = df[['CPF']].dropna().drop_duplicates()

            # Prepara os dados como lista de tuplas [(cpf1, False), (cpf2, False), ...]
            cpfs = [(str(cpf).strip(), False, False) for cpf in df['CPF']]

            if cpfs:
                cursor.executemany("INSERT INTO CPFs (CPF, PESQUISADO, CONFERIDO) VALUES (?, ?, ?)", cpfs)
                print(f"{len(cpfs)} CPFs inseridos na tabela CPFs.")
            else:
                print("Nenhum CPF válido encontrado no Excel.")

        else:
            print("Tabela CPFs já existe.")

        conn.commit()
        conn.close()

    except Exception as e:
        print(f"Erro ao configurar o banco Access: {str(e)}")
        raise

def registrar_erro(cpf, mensagem):
    try:
        connection_string = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            f"DBQ={ACCESS_DB};"
        )
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO Erros (CPF, MensagemErro, DataErro)
            VALUES (?, ?, ?)
        """, (cpf, mensagem[:255], datetime.now()))  # corta a mensagem se for muito longa
        conn.commit()
        conn.close()
        print(f"Erro registrado para o CPF {cpf}.")
    except Exception as e:
        print(f"Erro ao registrar erro no banco: {str(e)}")


def get_cpfs_nao_processados():
    """Retorna CPFs com PESQUISADO = False da tabela CPFs no Access"""
    try:
        connection_string = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            f"DBQ={ACCESS_DB};"
        )
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()

        cursor.execute("SELECT CPF FROM CPFs WHERE PESQUISADO = False")
        resultados = cursor.fetchall()
        
        cpfs = [linha[0] for linha in resultados]
        conn.close()
        return cpfs

    except Exception as e:
        print(f"Erro ao buscar CPFs não processados: {str(e)}")
        return []
    

def get_cpfs_pra_conferir():
    try:
        connection_string = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            f"DBQ={ACCESS_DB};"
        )
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()

        cursor.execute("SELECT CPF FROM CPFs WHERE CONFERIDO = False AND (Obs IS NULL OR Obs = '')")
        resultados = cursor.fetchall()
        
        cpfs = [linha[0] for linha in resultados]
        conn.close()
        return cpfs

    except Exception as e:
        print(f"Erro ao buscar CPFs pra conferir: {str(e)}")
        return []


def result_writer(queue):
    connection_string = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        f"DBQ={ACCESS_DB};"
    )
    
    # Estabelece a conexão
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        cpf = None
        try:
            result = queue.get(timeout=0.25)
            if result == "DONE":
                break
            
            cpf, ocorrencias = result
            dados = []
            for ocorrencia in ocorrencias:
                dados.append((
                    ocorrencia.get('Identificador', ''),
                    cpf,
                    ocorrencia.get('Rubrica', ''),
                    ocorrencia.get('Tipo_de_Ocorrencia', ''),
                    ocorrencia.get('Grupo_de_Ocorrencia', ''),
                    ocorrencia.get('Data_da_Transacao', ''),
                    ocorrencia.get('Data_de_Inicio', ''),
                    ocorrencia.get('Data_de_Termino', ''),
                    ocorrencia.get('Data_de_Invalidacao', ''),
                    ocorrencia.get('Dados_da_Invalidacao', ''),
                    datetime.now()
                ))
            
            if dados:
                cursor.executemany("""
                    INSERT INTO Ocorrencias 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, dados)
                conn.commit()
                print(f"Dados do CPF {cpf} salvos com sucesso no Access")
            else:
                print(f"Nenhuma ocorrência para o CPF {cpf}, nada foi salvo.")
                
            # Atualiza o CPF como 'PESQUISADO = True' na tabela CPFs
            cursor.execute("""
                UPDATE CPFs
                SET PESQUISADO = True
                WHERE CPF = ?
            """, (cpf,))
            conn.commit()
            print(f"CPF {cpf} marcado como PESQUISADO.")
            
        except Exception as e:
            if not cpf: 
                continue
            else:
                error_msg = f"ERRO NA INSERÇÃO NO BANCO: {type(e).__name__}: {str(e)}"
                registrar_erro(cpf, error_msg)
                print(f"Erro ao inserir dados do CPF {cpf}: {error_msg}")


def confere_writer(queue):
    connection_string = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        f"DBQ={ACCESS_DB};"
    )
    
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        cpf = None
        try:
            result = queue.get(timeout=0.25)
            if result == "DONE":
                break
            
            tudo_certo = True
            cpf, ocorrencias = result
            dados = []
            for ocorrencia in ocorrencias:
                dados.append((
                    ocorrencia.get('Identificador', ''),
                    ocorrencia.get('Correto', ''),
                    cpf,
                    ocorrencia.get('Rubrica', ''),
                    ocorrencia.get('Tipo_de_Ocorrencia', ''),
                    ocorrencia.get('Grupo_de_Ocorrencia', ''),
                    ocorrencia.get('Data_da_Transacao', ''),
                    ocorrencia.get('Data_de_Inicio', ''),
                    ocorrencia.get('Data_de_Termino', ''),
                    datetime.now()
                ))
                if not ocorrencia['Correto']: tudo_certo = False # Marca que teve erro em alguma ocorrência desse cpf
            
            if dados:
                cursor.executemany("""
                    INSERT INTO Ocorrencias_conferidas 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, dados)
                conn.commit()
                print(f"Dados do CPF {cpf} conferidos e salvos com sucesso no Access")
            else:
                print(f"Nenhuma ocorrência para o CPF {cpf}, nada foi salvo.")
            
            cursor.execute("""
                UPDATE CPFs
                SET CONFERIDO = TRUE
                WHERE CPF = ?
            """, (cpf,))
            
            if tudo_certo:
                cursor.execute("""
                UPDATE CPFs
                SET CORRETO = True
                WHERE CPF = ?
            """, (cpf,))

            conn.commit()
            print(f"CPF {cpf} marcado como PESQUISADO.")
            
        except Exception as e:
            if not cpf: 
                continue
            else:
                error_msg = f"CONFERENCIA: ERRO NA INSERÇÃO! {type(e).__name__}: {str(e)}"
                registrar_erro(cpf, error_msg)
                print(f"Erro ao inserir dados de conferência do CPF {cpf}: {error_msg}")


def corrigir_ocorrencias_sem_data_fim(chunk_cpfs, queue):
    driver = iniciar_chrome()
    realizar_login_with_credentials(driver, USUARIO_RHNET, SENHA_RHNET)
    
    for cpf in chunk_cpfs:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/#/sistemas")
            acessar_rhnet(driver)
            corrige_data_fim_RHNET(driver, cpf, queue)
            
        except Exception as e:
            erro = str(e)
            print(f"Erro no CPF {cpf}: {erro}")
            
            if 'no such element: Unable to locate element: {"method":"xpath","selector":"//*[text()="RHNet"]' in erro:
                print(">>> Tentando relogin...")
                try:
                    driver.get("https://aplicacoes.expresso.go.gov.br/#/sistemas")
                    realizar_login_with_credentials(driver, USUARIO_RHNET, SENHA_RHNET)
                    acessar_rhnet(driver)
                    # Tenta novamente o CPF atual
                    corrige_data_fim_RHNET(driver, cpf, queue)
                    continue
                except Exception as relogin_error:
                    print(f"Falha no relogin: {str(relogin_error)}")
            
            continue


def corrige_data_fim_RHNET(driver, cpf, queue):
    try:
        lista_vinculos = buscar_vinculos_por_cpf(driver, cpf)
        if lista_vinculos:
            for vinculo in lista_vinculos:
                ocorrencias = buscar_ocorrencias_por_valor(
                    driver, cpf, vinculo,
                    Tipo_de_Ocorrencia="Rubrica de Controle de Exclusão - Auxílio Aprimoramento Continuado - SEDUC",
                    Data_de_Inicio="01/04/2025",
                    Data_de_Termino="-",
                    Data_de_Invalidacao="-"
                )
                if ocorrencias:
                    for ocorrencia in ocorrencias:
                        time.sleep(1)
                        driver.find_element(By.CSS_SELECTOR, f'input[type="radio"][name="selRegistro"][value="{ocorrencia["Identificador"]}"]').click()
                        driver.find_element(By.NAME, "Alterar").click()
                        time.sleep(0.5)
                        driver.switch_to.window(driver.window_handles[-1])
                        time.sleep(0.5)
                        send_keys(driver, (By.NAME, "diaFimPagamento"), "30")
                        send_keys(driver, (By.NAME, "mesFimPagamento"), "04")
                        send_keys(driver, (By.NAME, "anoFimPagamento"), "2025")
                        time.sleep(0.5)
                        driver.find_element(By.NAME, "OK").click()
                        
                        WebDriverWait(driver, 10).until(EC.alert_is_present())
                        if alert_is_present(driver):
                            alerta = driver.switch_to.alert
                            if alerta.text != "Ocorrência de pagamentos e deduções especiais alterada com sucesso!":
                                raise Exception(alerta.text)
                            else:
                                alerta.accept()
                                
                        time.sleep(0.5)
                        driver.switch_to.window(driver.window_handles[0])
                        driver.switch_to.default_content()
                queue.put((cpf, ocorrencias))
    except Exception as e:
        error_msg = f"ERRO NO RHNET: {type(e).__name__}: {str(e)}"
        registrar_erro(cpf, error_msg)
        print(f"Erro ao corrigir ocorrências do CPF {cpf}: {error_msg}")
        
        
def confere_correcao_RHNET(driver, cpf, queue):
    try:
        lista_vinculos = buscar_vinculos_por_cpf(driver, cpf)
        if lista_vinculos:
            for vinculo in lista_vinculos:
                ocorrencias = buscar_ocorrencias_por_valor(
                    driver, cpf, vinculo,
                    Tipo_de_Ocorrencia="Rubrica de Controle de Exclusão - Auxílio Aprimoramento Continuado - SEDUC",
                    Data_de_Inicio="01/04/2025",
                    Data_de_Invalidacao="-"
                )
                if ocorrencias:
                    for ocorrencia in ocorrencias:
                        if ocorrencia["Data_de_Termino"] == "-":
                            print(f"Ocorrência de Identificador {ocorrencia['Identificador']} não foi corrigida corretamente!")
                            ocorrencia["Correto"] = False
                        else:
                            ocorrencia["Correto"] = True                           
                queue.put((cpf, ocorrencias))
                
    except Exception as e:
        error_msg = f"ERRO AO CONFERIR OCORRENCIA RHNET: {type(e).__name__}: {str(e)}"
        registrar_erro(cpf, error_msg)
        print(f"Erro ao conferir ocorrências do CPF {cpf}: {error_msg}")


def conferir_ocorrencias(chunk_cpfs, queue):
    driver = iniciar_chrome()
    realizar_login_with_credentials(driver, USUARIO_RHNET, SENHA_RHNET)
    
    for cpf in chunk_cpfs:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/#/sistemas")
            acessar_rhnet(driver)
            confere_correcao_RHNET(driver, cpf, queue)
        except Exception as e:
            error_msg = f"ERRO AO ACESSAR RHNET: {type(e).__name__}: {str(e)}"
            registrar_erro(cpf, error_msg)
            print(f"Erro ao acessar o RHNET para conferir o CPF {cpf}: {error_msg}")
            continue


def corrigir_ocorrencias_sem_data_fim(chunk_cpfs, queue):
    driver = iniciar_chrome()
    realizar_login_with_credentials(driver, USUARIO_RHNET, SENHA_RHNET)
    
    for cpf in chunk_cpfs:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/#/sistemas")
            acessar_rhnet(driver)
            corrige_data_fim_RHNET(driver, cpf, queue)
            
        except Exception as e:
            erro = str(e)
            print(f"Erro no CPF {cpf}: {erro}")
            
            if 'no such element: Unable to locate element: {"method":"xpath","selector":"//*[text()="RHNet"]' in erro:
                print(">>> Tentando relogin...")
                try:
                    driver.get("https://aplicacoes.expresso.go.gov.br/#/sistemas")
                    realizar_login_with_credentials(driver, USUARIO_RHNET, SENHA_RHNET)
                    acessar_rhnet(driver)
                    # Tenta novamente o CPF atual
                    corrige_data_fim_RHNET(driver, cpf, queue)
                    continue
                except Exception as relogin_error:
                    print(f"Falha no relogin: {str(relogin_error)}")
            
            continue
        

def corrigir_ocorrencias_multiprocessamento(lista_cpfs):
    chunk_size = max(1, len(lista_cpfs) // 4)
    chunks = [lista_cpfs[i:i + chunk_size] for i in range(0, len(lista_cpfs), chunk_size)]

    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()

    processes = []
    for chunk in chunks:
        p = Process(target=corrigir_ocorrencias_sem_data_fim, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()

    # Encerra o processo de escrita
    result_queue.put("DONE")
    writer_process.join()
    
    
def conferir_ocorrencias_multiprocessamento(lista_cpfs):
    chunk_size = max(1, len(lista_cpfs) // 4)
    chunks = [lista_cpfs[i:i + chunk_size] for i in range(0, len(lista_cpfs), chunk_size)]

    result_queue = Queue()
    writer_process = Process(target=confere_writer, args=(result_queue,))
    writer_process.start()

    processes = []
    for chunk in chunks:
        p = Process(target=conferir_ocorrencias, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()

    # Encerra o processo de escrita
    result_queue.put("DONE")
    writer_process.join()


if __name__ == "__main__":
        # Prepara o banco Access
    if Path(ACCESS_DB).exists():
        setup_access_database()
    
    # Pega apenas CPFs não pesquisados
    lista_cpfs = get_cpfs_pra_conferir()
    if not lista_cpfs:
        print("Todos os CPFs já foram pesquisados!")
        exit()
    
    corrigir_ocorrencias_multiprocessamento(lista_cpfs)
    # confere se as ocorrências foram inseridas corretamente 
    #conferir_ocorrencias_multiprocessamento(lista_cpfs)
    
    print("Processamento concluído!")