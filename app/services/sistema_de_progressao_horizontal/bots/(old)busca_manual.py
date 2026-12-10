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
from app.services.sistema_de_progressao_horizontal.bots.registro_bots import get_last_run_time, get_record_count, get_tempo_afastamento_count, get_busca_manual_count
from dateutil.relativedelta import relativedelta

data_agora = datetime.now()
date_format = f"%d/%m/%Y"

load_dotenv()

# Ocorrências rhnet
afastamentos_permitidos = [
    'Licença para Tratar de Interesses Particulares',
    'Licença para Tratar de Interesses Particulares - Decisão Judicial',
    'Prorrogação de Licença por Motivo de Doença em Pessoa da Família sem Remuneração',
    'Suspende Remuneração',
    'Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado',
    'Afastamento - Servidor Aposentado Aguardando Movimentação para Goiás Previdência',
    'Aposentadoria Compulsória - Proporcional - Com paridade',
    'Aposentadoria Compulsória - Proporcional - Sem paridade',
    'Aposentadoria Voluntária - Integral - Com paridade',
    'Aposentadoria Voluntária - Integral - Sem paridade',
    'Aposentadoria Voluntária- Proporcional - Sem paridade',
    'Aposentadoria por invalidez - Integral - Sem paridade',
    'Aposentadoria por invalidez - Proporcional - Com paridade',
    'Aposentadoria por invalidez - Proporcional - Sem paridade',
    'Averbação de Tempo de Contribuição para Concessão de Aposentadoria',
    'Reversão de Aposentadoria',
    'Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo',
    'Afastamento para Exercício de Mandato Eletivo Com Opção pela Remuneração do Cargo Efetivo'
]

# Executa o bot apenas com CPF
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
                # Filtrar afastamento:
                # if len(colunas) == 10 and colunas[4].text == "Afastamento" and colunas [3].text in afastamentos_permitidos:
                condicao_afastamento = (len(colunas) == 10 and colunas[4].text == "Afastamento" and colunas[3].text in afastamentos_permitidos)
                condicao_exclusao = (len(colunas) == 10 and colunas[4].text == "Exclusao" and colunas[7].text == "-" and colunas[8].text == "-")

                if condicao_afastamento or condicao_exclusao:
                    data_ini = datetime.strptime(colunas[6].text, "%d/%m/%Y")
                    data_fim = datetime.strptime(colunas[7].text, "%d/%m/%Y") if colunas[7].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                    data_invalidado = datetime.strptime(colunas[8].text, "%d/%m/%Y") if colunas[8].text != "-" else datetime.strptime("01/01/1900", "%d/%m/%Y")
                    nova_linha = pd.DataFrame([{"cpf": dado.cpf, "vinculo": vinculo, "ocorrencia": colunas[4].text, "inicio": data_ini, "fim": data_fim, "invalidado": data_invalidado}])
                    if df_afastamentos.empty:
                        df_afastamentos = nova_linha
                    elif not nova_linha.empty:
                        df_afastamentos = pd.concat([df_afastamentos, nova_linha], ignore_index=True)
            clear(browser,(By.NAME, 'filtroGridRh'))
            queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos}) 
            df_afastamentos = df_afastamentos.drop(df_afastamentos.index)  # Remove todas as linhas

        browser.find_element(By.XPATH,"//input[@value='Cancelar']").click()
    browser.quit()

#Executa o bot com vínculo e cpf
def buscar_rh_vinculo_definido(dados, queue, datas_progressao):
    browser = None
    max_retries = 3
    retry_count = 0

    def processar_tabela_por_filtro(browser, wait, dado, data_ultima_progressao, data_analise, tipo_busca):
        df_resultados = pd.DataFrame(columns=["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"])
        
        try:
            # Data de corte
            if data_ultima_progressao and not pd.isna(data_ultima_progressao):
                data_corte = data_ultima_progressao
            elif data_analise and not pd.isna(data_analise):
                data_corte = data_analise - relativedelta(years=2)
            else:
                data_corte = None

            # 🔧 APLICAR FILTRO ESPECÍFICO
            filtro_element = wait.until(EC.presence_of_element_located((By.NAME, 'filtroGridRh')))
            clear(browser, (By.NAME, 'filtroGridRh'))
            
            if tipo_busca == "afastamento":
                send_keys(browser, (By.NAME, 'filtroGridRh'), 'Afastamento')
            elif tipo_busca == "exclusao":
                send_keys(browser, (By.NAME, 'filtroGridRh'), 'exclusao')
            
            time.sleep(2)  # Aguarda filtro ser aplicado
            
            # 🔧 PROCESSAR TABELA COM FILTRO APLICADO
            tabela = wait.until(EC.presence_of_element_located(
                (By.XPATH,"/html/body/form/center/div/div[2]/div/div[2]/table")))
            
            print(f"🔍 Processando {tipo_busca} para CPF {dado.cpf}")
            registros_encontrados = 0
            
            linhas = tabela.find_elements(By.TAG_NAME, "tr")
            print(f"📊 Total de linhas na tabela: {len(linhas)}")
            
            for linha in linhas:
                try:
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                    
                    # 🔧 CONDIÇÕES ESPECÍFICAS PARA CADA TIPO
                    if tipo_busca == "afastamento":
                        condicao = (len(colunas) == 10 and 
                                  colunas[4].text.lower() == "afastamento" and 
                                  colunas[3].text in afastamentos_permitidos)
                        tipo_ocorrencia = colunas[3].text
                        
                    elif tipo_busca == "exclusao":
                        condicao = (len(colunas) == 10 and 
                                  colunas[4].text.lower() == "exclusao" and 
                                  colunas[7].text == "-" and 
                                  colunas[8].text == "-")
                        tipo_ocorrencia = "Exclusão do Serviço"  # Nome padrão para exclusões
                    else:
                        condicao = False
                        tipo_ocorrencia = ""
                        
                    if condicao:
                        print(f"✅ Encontrado {tipo_busca}: {tipo_ocorrencia}")
                        
                        data_ini = datetime.strptime(colunas[6].text, "%d/%m/%Y")
                        data_fim_str = colunas[7].text
                        data_invalidado_str = colunas[8].text

                        # 🔧 LÓGICA DE FILTRO MAIS CLARA
                        incluir_registro = True

                        if data_corte:
                            if tipo_busca == "exclusao":
                                incluir_registro = data_ini > data_corte
                                print(f"📅 Exclusão - Data início: {data_ini.strftime('%d/%m/%Y')}, Data corte: {data_corte.strftime('%d/%m/%Y')}, Incluir: {incluir_registro}")
                        
                            elif tipo_busca == "afastamento":
                                incluir_registro = data_ini > data_corte
                                print(f"📅 Afastamento - Data início: {data_ini.strftime('%d/%m/%Y')}, Data corte: {data_corte.strftime('%d/%m/%Y')}, Incluir: {incluir_registro}")

                        # if data_ultima_progressao and data_analise:
                        #     effective_end = datetime.now()
                            
                        #     if data_invalidado_str != "-":
                        #         effective_end = datetime.strptime(data_invalidado_str, "%d/%m/%Y")
                        #     elif data_fim_str != "-":
                        #         effective_end = datetime.strptime(data_fim_str, "%d/%m/%Y")
                            
                        #     # Incluir se há sobreposição com o período de análise
                        #     incluir_registro = (data_ini <= data_analise and effective_end >= data_ultima_progressao)
                        
                        if incluir_registro:
                            nova_linha = pd.DataFrame([{
                                "cpf": dado.cpf,
                                "vinculo": dado.vinculo,
                                "ocorrencia": tipo_ocorrencia,
                                "inicio": data_ini,
                                "fim": datetime.strptime(data_fim_str, "%d/%m/%Y") if data_fim_str != "-" else None,
                                "invalidado": datetime.strptime(data_invalidado_str, "%d/%m/%Y") if data_invalidado_str != "-" else None
                            }])
                            
                            df_resultados = pd.concat([df_resultados, nova_linha], ignore_index=True)
                            registros_encontrados += 1
                            print(f"📝 Adicionado: {tipo_ocorrencia} - Início: {data_ini}")
                            
                except Exception as e:
                    print(f"⚠️ Erro ao processar linha: {str(e)}")
                    continue
            
            print(f"📊 {tipo_busca} - Registros encontrados: {registros_encontrados}")
            return df_resultados
            
        except Exception as e:
            print(f"❌ Erro ao processar {tipo_busca}: {str(e)}")
            return df_resultados

    while retry_count < max_retries:
        try:
            # Configuração do Chrome
            chrome_options = Options()
            # chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            
            browser = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            browser.get("https://aplicacoes.expresso.go.gov.br/")
            browser.implicitly_wait(10)
            
            # Login
            browser.find_element(By.NAME, "usernameUserInput").send_keys(os.getenv('ACESSO_RHNET'))
            browser.find_element(By.NAME,"password").send_keys(os.getenv('SENHA_RHNET'))
            browser.find_element(By.XPATH,"//*[@id='loginForm']/button").click()
            
            wait = WebDriverWait(browser, 30)
            
            # Encontrar e clicar RHNET
            for i in range(1, 101):
                div = browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").text
                if "RHNet" in div:
                    browser.find_element(By.XPATH,"/html/body/app-root/app-main/div/div/div/app-sistemas/div/p-dataview/div/div[2]/div/div[" + str(i) + "]").click()
                    break
            
            # Muda de frame e clica "Consulta Ocorrências"
            browser.switch_to.frame("principal")
            browser.execute_script("arguments[0].click();", 
                                 browser.find_element(By.XPATH, '//*[text()="Consulta Ocorrências"]'))
            
            # Processa cada linha
            for dado in dados:
                print(f"\n🔍 === PROCESSANDO CPF: {dado.cpf}, Vínculo: {dado.vinculo} ===")
                
                # 🔧 INICIALIZAR UM DATAFRAME VAZIO PARA CADA CPF
                df_afastamentos_completo = pd.DataFrame(columns=["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"])
                
                key = (dado.cpf, str(dado.vinculo))
                data_ultima_progressao, data_analise = datas_progressao.get(key, (None, None))
                
                attempt = 0
                max_attempts = 3

                while attempt < max_attempts:
                    try:
                        # Fechar popups
                        try:
                            browser.implicitly_wait(1)
                            browser.find_element(By.NAME,"Cancelar").click()
                            browser.implicitly_wait(10)
                        except:
                            pass
                        
                        # Pesquisa CPF
                        browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").clear()
                        browser.find_element(By.XPATH,"/html/body/form/center/table/tbody/tr/td[2]/input").send_keys(dado.cpf)
                        browser.find_element(By.XPATH,"//input[@value='Consultar CPF']").click()

                        # Tratamento de alertas
                        time.sleep(1)
                        if alert_is_present(browser):
                            alert = browser.switch_to.alert
                            alert_text = alert.text.lower()
                            alert.accept()
                            
                            print(f"⚠️ Alerta: {alert_text}")

                            if ("cpf inexistente" in alert_text or 
                                "não encontrado" in alert_text or
                                "não pode acessar dados" in alert_text):
                                df_erro = pd.DataFrame([{
                                    "cpf": dado.cpf,
                                    "vinculo": dado.vinculo,
                                    "ocorrencia": "CPF INEXISTENTE",
                                    "inicio": None,
                                    "fim": None,
                                    "invalidado": None
                                }])
                                queue.put({"cpf": dado.cpf, "dataframe": df_erro})
                                break
                            else:
                                attempt += 1
                                continue
                        
                        # Seleção de vínculo
                        try:
                            selectElement = wait.until(EC.presence_of_element_located((By.NAME,"codVinculo")))
                            options = selectElement.find_elements(By.TAG_NAME, "option")
                            vinculo_values = [opt.get_attribute("value") for opt in options]
                            
                            print(f"📋 Vínculos disponíveis: {vinculo_values}")
                            
                            if str(dado.vinculo) not in vinculo_values:
                                df_erro = pd.DataFrame([{
                                    "cpf": dado.cpf,
                                    "vinculo": dado.vinculo,
                                    "ocorrencia": "VINCULO DESATIVADO",
                                    "inicio": None,
                                    "fim": None,
                                    "invalidado": None
                                }])
                                queue.put({"cpf": dado.cpf, "dataframe": df_erro})
                                break
                            
                            if selectElement.get_attribute("disabled") != "true":
                                Select(selectElement).select_by_value(str(dado.vinculo))
                                wait.until(EC.presence_of_element_located((By.XPATH,"//input[@value='Consultar']"))).click()
                            
                        except Exception as e:
                            print(f"❌ Erro ao selecionar vínculo: {str(e)}")
                            attempt += 1
                            continue

                        # 🔧 BUSCAR AFASTAMENTOS PRIMEIRO (SEPARADAMENTE)
                        print("🔍 === BUSCANDO AFASTAMENTOS ===")
                        df_afastamentos = processar_tabela_por_filtro(browser, wait, dado, data_ultima_progressao, data_analise, "afastamento")
                        
                        # 🔧 BUSCAR EXCLUSÕES DEPOIS (SEPARADAMENTE)
                        print("🔍 === BUSCANDO EXCLUSÕES ===")
                        df_exclusoes = processar_tabela_por_filtro(browser, wait, dado, data_ultima_progressao, data_analise, "exclusao")
                        
                        # 🔧 COMBINAR TODOS OS RESULTADOS
                        print(f"📊 Afastamentos encontrados: {len(df_afastamentos)}")
                        print(f"📊 Exclusões encontradas: {len(df_exclusoes)}")
                        
                        if not df_afastamentos.empty:
                            df_afastamentos_completo = pd.concat([df_afastamentos_completo, df_afastamentos], ignore_index=True)
                        
                        if not df_exclusoes.empty:
                            df_afastamentos_completo = pd.concat([df_afastamentos_completo, df_exclusoes], ignore_index=True)
                        
                        # Limpar filtro final
                        clear(browser, (By.NAME, 'filtroGridRh'))
                        
                        print(f"📊 === TOTAL FINAL PARA CPF {dado.cpf}: {len(df_afastamentos_completo)} registros ===")
                        
                        # 🔧 ENVIAR RESULTADO FINAL
                        queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos_completo})
                        
                        # Cancelar e sair do loop
                        browser.find_element(By.XPATH,"//input[@value='Cancelar']").click()
                        break
                        
                    except Exception as e:
                        attempt += 1
                        print(f"⚠️ Tentativa {attempt} falhou: {str(e)}")
                        
                        if attempt == max_attempts:
                            print(f"❌ Falhou após {max_attempts} tentativas")
                            queue.put({"cpf": dado.cpf, "dataframe": df_afastamentos_completo})
                        else:
                            try:
                                browser.switch_to.default_content()
                                browser.switch_to.frame("principal")
                                browser.execute_script("arguments[0].click();", 
                                                     browser.find_element(By.XPATH, '//*[text()="Consulta Ocorrências"]'))
                                time.sleep(1)
                            except:
                                pass
            return
            
        except Exception as e:
            retry_count += 1
            print(f"❌ Tentativa {retry_count} do processo falhou: {str(e)}")
            if retry_count == max_retries:
                raise Exception(f"Falhou após {max_retries} tentativas: {str(e)}")
            time.sleep(2)
            
        finally:
            if browser:
                try:
                    browser.quit()
                except:
                    pass

def result_writer(queue, connection_string):
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:
        try:
            result = queue.get(timeout=0.25)
            if result == "DONE":
                break
            dataframe = result.get("dataframe")
            for _, ocorr in dataframe.iterrows():

                inicio_str = ocorr["inicio"].strftime("%Y-%m-%d") if not pd.isna(ocorr["inicio"]) else None
                fim_str = ocorr["fim"].strftime("%Y-%m-%d") if not pd.isna(ocorr["fim"]) else None
                invalidado_str = ocorr["invalidado"].strftime("%Y-%m-%d") if not pd.isna(ocorr["invalidado"]) else None

                cursor.execute("""
                    INSERT INTO ResultadoBuscarAfastamentos 
                        (cpf, vinculo, ocorr, inicio, fim, invalidado) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (ocorr["cpf"], ocorr["vinculo"], ocorr["ocorrencia"], inicio_str, fim_str, invalidado_str))
            cursor.execute("""
                UPDATE BuscarAfastamentos 
                SET ok = 'ok'
                WHERE cpf = ?
            """, (result.get("cpf"),))
            conn.commit()
        except Empty:
            continue
    conn.close()

def buscar_rh_multiprocessamento():
    # Conexão com o banco de dados
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    # Teste coleta 'data_ultima_progressao' e 'data_analise'
    relatorio = pd.read_excel(
        os.path.expanduser(r'~/Desktop/RelatorioEstendidoPH.xlsx'),
        usecols=['cpf', 'vinculo', 'data_ultima_progressao', 'data_analise'],
        parse_dates=['data_ultima_progressao', 'data_analise']
    )

    datas_progressao = {
        (row['cpf'], str(int(row['vinculo']))): (
            row['data_ultima_progressao'], 
            row['data_analise']
        )
        for _, row in relatorio.iterrows()
    }
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM BuscarAfastamentos")
            cursor.execute("DELETE FROM ResultadoBuscarAfastamentos")
            conn.commit()

            excel_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'ProgHorizontal.xlsx')

            df = pd.read_excel(excel_path, usecols=['cpf', 'vinculo'])

            for _, row in df.iterrows():
                cursor.execute("""
                    INSERT INTO BuscarAfastamentos (cpf, vinculo, ok)
                    VALUES (?, ?, NULL)
                """, (row['cpf'], row['vinculo']))
            conn.commit()

            rows = cursor.execute("SELECT cpf, vinculo FROM BuscarAfastamentos WHERE ok IS NULL").fetchall()

        # Divide a lista em pedaços
        chunk_size = max(len(rows) // 10, 1)
        chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]

        # Cria o processo para escrever os resultados
        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue, connection_string))
        writer_process.start()

        # Cria processos para abrir as páginas
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_rh_vinculo_definido, args=(chunk, result_queue, datas_progressao))
            processes.append(p)
            p.start()

        timeout = 60 * 30
        start_time = time.time()

        while any(p.is_alive() for p in processes):
            if time.time() - start_time > timeout:
                for p in processes:
                    p.terminate()
                raise TimeoutError("Tempo limite")
            time.sleep(5)

        # Envia uma mensagem para o processo de escrita para terminar
        result_queue.put("DONE")
        writer_process.join(timeout=10)

        # Novo log para registro:

    except Exception as e:
        print(f"Error: {e}")
        raise

def alert_is_present(driver: webdriver) -> bool:
    try:  
        # Tenta acessar o alerta. Se não existir, uma exceção será lançada
        driver.switch_to.alert
        # Retorna True se o alerta estiver presente
        return True
    except:
        # Retorna False se o alerta não estiver presente
        return False