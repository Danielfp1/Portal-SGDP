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
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException

# Imports locais
from app.utils.selenium_utils import clear, select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos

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
    driver.maximize_window()
    # realizar_login_expresso(driver)
    realizar_login_portal_antigo(driver)

    # Clica no RHNet via JavaScript, sem depender da posição do elemento na tela
    WebDriverWait(driver, 20).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="RHNet"]')))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))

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
    """

    # Inicializa o contador de modulações
    num_modulacoes = 0

    # Inicializa o diretório de downloads   
    download_dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    limpar_diretorio(download_dir)

    # Verifica se há vínculos
    if len(vinculos) == 0:
        return 0

    # Inicia o driver
    driver = iniciar_chrome(download_path=download_dir)
    realizar_login_mdl(driver)

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()

    # Preenche o CPF
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(vinculos[0]['cpf'])
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()  # Remove o foco do campo de CPF para consultar

    # Inicializa o contador de modulações
    num_modulacoes = 0

    # Seleciona cada vinculo nos meses 3 e 8 de cada ano entre 2018 e 2023
    for vinculo in vinculos:

        # Verfica o período a ser pesquisado
        data_inicio = datetime.strptime(vinculo['data_inicio'], '%d/%m/%Y')
        data_fim = datetime.strptime(vinculo['data_fim'], '%d/%m/%Y') if vinculo.get('data_fim') else datetime.now()

        # Cria intervalos de 6 meses nos meses 3 e 8
        intervalos = []
        while data_inicio <= data_fim:
            intervalos.append((data_inicio, data_inicio + timedelta(days=180)))
            data_inicio += timedelta(days=180)

        for intervalo in intervalos:
            # Periodo utilizado nos calculos
            data = intervalo[0].strftime('%d/%m/%Y')

            # Seleciona o vínculo
            select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])

            # Muda a data da modulação
            while True:
                try:
                    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
                    break
                except StaleElementReferenceException:
                    pass
            
            clear(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'))
            send_keys(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'), data)
            
            # Clica no botão de consultar
            click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
            time.sleep(1) # Aguarda a tabela carregar ou o modal aparecer

            try:
                # 1. Respiro para evitar que o servidor trave o arquivo (Race Condition)
                time.sleep(0.5)
                
                # Clica para exportar
                click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
                
                # 2. Aguarda a resposta do servidor e verifica a tela de erro ASP.NET
                time.sleep(1)
                erros_servidor = driver.find_elements(By.XPATH, "//*[contains(text(), 'Server Error in') or contains(text(), 'Nullable object must have a value') or contains(text(), 'being used by another process')]")
                
                if erros_servidor:
                    print(f"WARN: Erro do servidor ASP.NET detectado para {data}. Recuperando sessão...")
                    driver.back()
                    time.sleep(1)
                    continue # Pula para o próximo intervalo sem incrementar o contador

                # 3. Só incrementa se o clique passou sem erros do servidor e sem modais
                num_modulacoes += 1

            except ElementClickInterceptedException:
                # Se o clique foi interceptado, geralmente é o modal de "Nenhuma lotação/resumo encontrada"
                try:
                    click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                except Exception:
                    pass
                # Apenas continua para o próximo mês. NÃO incrementa o contador.
                continue
                
            except Exception as e:
                print(f"Erro inesperado em {data}: {e}")
                continue

    # --- Lógica de Download com Timeout de Segurança ---
    if num_modulacoes == 0:
        return ""

    timeout_start = time.time()
    timeout_seconds = num_modulacoes * 25

    while True:
        num_baixados = contar_arquivos(download_dir)
        if num_baixados >= num_modulacoes:
            break
        if time.time() - timeout_start > timeout_seconds:
            print(f"WARN: Timeout no download. Esperados: {num_modulacoes}, Baixados: {num_baixados}")
            break
        time.sleep(1)

    time.sleep(2) # Pausa de segurança final antes de juntar

    # Junta os PDFs
    output_file = os.path.join(download_dir, vinculos[0]['cpf'] + ".pdf")
    juntar_pdfs(download_dir, output_file)

    # Retorna o nome do arquivo
    return output_file

    #     for intervalo in intervalos:

    #         # Periodo utilizado nos calculos
    #         data = intervalo[0].strftime('%d/%m/%Y')
        
    #         # Incrementa o contador de modulações
    #         num_modulacoes += 1

    #         # Seleciona o vínculo
    #         select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])

    #         # Muda a data da modulação
    #         while True:
    #             try:
    #                 WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
    #                 break
    #             except StaleElementReferenceException as e:
    #                 pass
    #         clear(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'))
    #         send_keys(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'), data)
            
    #         # Clica no botão de consultar e exporta modulação
    #         click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
    #         try:
    #             click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
            
    #         # Tenta fechar modal de erro e pesquisar novamente
    #         except ElementClickInterceptedException:
    #             click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
    #             select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])
    #             data_modulacao = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
    #             data_modulacao.clear()
    #             data_modulacao.send_keys(data)
    #             click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
    #             click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))

    # # Aguarda todos os PDFs serem baixados
    # while contar_arquivos(download_dir) < num_modulacoes:
    #     time.sleep(1)

    # # Junta os PDFs
    # output_file = os.path.join(download_dir, vinculos[0]['cpf'] + ".pdf")
    # juntar_pdfs(download_dir, output_file)

    # # Retorna o nome do arquivo
    # return output_file