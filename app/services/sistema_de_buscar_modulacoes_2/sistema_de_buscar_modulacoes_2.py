# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import List

# Imports de terceiros
from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException, NoSuchElementException

# Imports locais
from app.utils.selenium_utils import clear, select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs_2, contar_arquivos_2
from app.services.sistema_de_documentos_sei.sgdp.bot_mdl import realizar_login_portal_antigo

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def consultar_vinculos_rhnet(cpf: str) -> list:
    """
    Consults the user's bonds on RHNet using the provided CPF.

    Args:
        cpf (str): The CPF to be used for the query.

    Returns:
        list: A list containing the user's bonds.
    """

    # Inicializa flag de inclusão para verificar por lançamentos de funções comissionadas.
    flag_multiplas_inclusoes = False

    # Inicia o driver
    driver = iniciar_chrome()
    # realizar_login_portal_antigo(driver)
    realizar_login_expresso(driver)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="RHNet"]'))).click()

    # Consulta de vínculos
    switch_to_frame(driver, (By.NAME, 'principal'))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
    send_keys(driver, (By.NAME, 'CPF'), formatar_cpf(cpf))
    click(driver, (By.NAME, 'Consultar'))

    try:

        # Seleciona o vínculo para buscar os dados e as datas de início e fim na tabela de ocorrencias
        vinculos: List[dict] = []
        selectElement = find(driver, (By.NAME, 'codVinculo'))
        options = selectElement.find_elements(By.TAG_NAME, 'option')
        options = [option.text for option in options]

    except Exception:

        time.sleep(2) # Aguarda 2 segundos antes de retornar para o usuário não achar que houve erro
        return {"status": "error", "message": "Não foi possível buscar os vínculos desse servidor."}

    for i in range(len(options)):
        # Ignora o primeiro item
        if i == 0:
            continue

        # Ignora os cargos de acerto. Separa o codigo do vinculo para evitar buscar o numero 84 no numero do codigo.
        aux_acerto = options[i].split("[")[0]
        if '84' in aux_acerto or 'ACERTO' in aux_acerto:
            continue

        # Dicionário de vínculo
        vinculo = {}
        vinculo['cpf'] = formatar_cpf(cpf)
        vinculo['cargo'] = options[i]
        vinculo['vinculo'] = options[i].split("[")[1].replace("]", "")
        wait_for_staleness_or_timeout(driver, (By.NAME, 'nome'))
        vinculo['nome'] = driver.find_element(By.NAME, 'nome').get_attribute('value')

        # Consulta o vínculo, verificando se o vínculo já foi adicionado à lista de vínculos.
        if not any(vinculo['vinculo'] in v['vinculo'] for v in vinculos):
            Select(WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'codVinculo')))).select_by_index(i)
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'Consultar'))).click()
            
            wait_for_staleness_or_timeout(driver, (By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody'))

            # Percorre tabela para buscar inclusao e exclusao
            tbody = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody')))
            trs = WebDriverWait(tbody, 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'tr')))
            for i in range(len(trs)):

                # Pega todas as colunas da linha
                try:
                    tds = WebDriverWait(trs[i], 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'td')))
                except StaleElementReferenceException:
                    tbody = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody')))
                    trs = WebDriverWait(tbody, 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'tr')))
                    tds = WebDriverWait(trs[i], 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'td')))

                # Verifica se a ocorrencia está invalidada
                if tds[8].text != "-" or tds[9].text != "":
                    continue

                # Pega a data de início e fim do vínculo. Tenta verificar pela inclusão de uma função comissionada no mesmo vínculo.
                if tds[4].text == "Inclusao" and "data_inicio" not in vinculo:
                    vinculo['data_inicio'] = tds[6].text

                elif tds[4].text == "Inclusao":
                    flag_multiplas_inclusoes = True

                elif tds[4].text == "Exclusao" and flag_multiplas_inclusoes:
                    flag_multiplas_inclusoes = False
                
                elif tds[4].text == "Exclusao":
                    vinculo['data_fim'] = tds[6].text

            # Adiciona o vínculo à lista de vínculos
            vinculos.append(vinculo)

    # Retorna a lista de vínculos
    return {"status": "success", "message": "Vínculos buscados com sucesso", "vinculos": vinculos}

def baixar_modulacoes(vinculos: list):
    """
    Baixa as modulações dos vínculos fornecidos.
    Pula intervalos que exibem "Nenhuma lotação encontrada."
    """
    pdfs_a_serem_baixados = 0

    try:
        download_dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    except (KeyError, RuntimeError):
        download_dir = os.path.abspath(os.path.join("tmp", "modulacoes_downloads"))
    
    os.makedirs(download_dir, exist_ok=True)
    limpar_diretorio(download_dir)

    if not vinculos:
        return ""

    driver = None
    try:
        driver = iniciar_chrome(download_path=download_dir)
        if not driver:
            return ""
            
        realizar_login_mdl(driver)

        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'lblNomeSistema'))).click()
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()

        # Input CPF once
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(vinculos[0]['cpf'])
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()
        time.sleep(1)

        for vinculo in vinculos:
            if 'data_inicio' not in vinculo or not vinculo['data_inicio']:
                continue
            try:
                data_inicio = datetime.strptime(vinculo['data_inicio'], '%d/%m/%Y')
                data_fim = datetime.strptime(vinculo['data_fim'], '%d/%m/%Y') if vinculo.get('data_fim') else datetime.now()
            except ValueError:
                continue

            current_date_for_interval = data_inicio
            while current_date_for_interval <= data_fim:
                data_str = current_date_for_interval.strftime('%d/%m/%Y')
                current_date_for_interval += timedelta(days=180)

                try:
                    # Select bond and date
                    select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])
                    date_field_locator = (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')
                    WebDriverWait(driver, 10).until(EC.element_to_be_clickable(date_field_locator))
                    clear(driver, date_field_locator)
                    send_keys(driver, date_field_locator, data_str)
                    
                    # Click consult
                    click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
                    time.sleep(1)

                    # KEY LOGIC: CHECK FOR "NO DATA" MESSAGE *BEFORE* TRYING TO CLICK PDF
                    try:
                        no_data_element = driver.find_element(By.XPATH, "//*[contains(text(),'Nenhum resumo disponível.')]")
                        if no_data_element.is_displayed():
                            # print(f"INFO: 'Nenhum resumo disponível' para data {data_str}. Pulando download.")
                            continue
                    except NoSuchElementException:
                        # print(f"INFO: modulação encontrada para data {data_str}. Tentando gerar PDF.")
                        pass
                    
                    # click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
                    # pdfs_a_serem_baixados += 1
                    # print(f"SUCCESS: PDF para {data_str} solicitado. Total esperado: {pdfs_a_serem_baixados}")

                    # Aguarda 1.5 segundos ANTES de clicar para evitar que o 
                    # servidor gere dois arquivos no mesmo segundo e trave o arquivo
                    time.sleep(0.5) 
                    
                    click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
                    
                    # 1. Aguarda tempo para o servidor responder (download ou erro)
                    time.sleep(1)
                    
                    # 2. Verifica se a tela amarela de erro do ASP.NET foi carregada
                    # (Expandi o XPath para cobrir essa mensagem de arquivo em uso também por segurança)
                    erros_servidor = driver.find_elements(By.XPATH, "//*[contains(text(), 'Server Error in') or contains(text(), 'Nullable object must have a value') or contains(text(), 'being used by another process')]")
                    
                    if erros_servidor:
                        print(f"WARN: Erro interno do sistema ao gerar PDF para {data_str}. Recuperando sessão...")
                        driver.back() # Retorna para a tela de consulta
                        time.sleep(1) # Aguarda o DOM recarregar
                        continue 
                    
                    # 3. Se não deu erro, computa o PDF na fila de download
                    pdfs_a_serem_baixados += 1

                except ElementClickInterceptedException:
                    print(f"WARN: Click interceptado em {data_str}, provavelmente por um modal de 'sem dados'. Tentando fechar e continuar.")
                    try:
                        # Attempt to close the modal and move on
                        click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                    except Exception:
                        print(f"WARN: Não foi possível fechar o modal de interceptação.")
                    continue
                except Exception as e:
                    print(f"ERROR: Erro inesperado ao processar o intervalo {data_str}: {e}")
                    continue

        # --- Download waiting logic ---
        if pdfs_a_serem_baixados == 0:
            # print("INFO: Nenhum PDF foi gerado para download.")
            return ""

        timeout_start = time.time()
        timeout_seconds = pdfs_a_serem_baixados * 25
        
        while True:
            num_files = contar_arquivos_2(download_dir) 
            if num_files >= pdfs_a_serem_baixados:
                break
            if time.time() - timeout_start > timeout_seconds:
                print(f"WARN: Timeout esperando por downloads. Esperados: {pdfs_a_serem_baixados}, Baixados: {num_files}")
                break
            time.sleep(1)
        
        time.sleep(2) 

        # --- Merging logic ---
        sanitized_cpf = vinculos[0]['cpf'].replace('.', '').replace('-', '')
        output_file = os.path.join(download_dir, f"{sanitized_cpf}.pdf")
        
        success = juntar_pdfs_2(download_dir, output_file) 

        if success:
            return output_file
        else:
            print(f"ERROR: Falha ao juntar os PDFs para {sanitized_cpf}.")
            return ""
 
    except UnexpectedAlertPresentException as e_alert:
        print(f"ERROR: Alerta inesperado: {e_alert.alert_text if hasattr(e_alert, 'alert_text') else e_alert}")
        if driver:
            try:
                alert = driver.switch_to.alert
                alert.accept()
            except Exception as e_alert_handle:
                 print(f"ERROR: Não foi possível lidar com o alerta: {e_alert_handle}")
        return ""
    except Exception as e_global:
        print(f"ERROR: Um erro global ocorreu em baixar_modulacoes: {e_global}")
        import traceback
        traceback.print_exc() 
        return ""
    finally:
        if driver:
            driver.quit()