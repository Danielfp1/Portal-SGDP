# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import List
import re

# Imports de terceiros
from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException
import socketio

# Imports locais
from app.utils.selenium_utils import clear, select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome
#from app.utils.expresso_utils import realizar_login as realizar_login_expresso
#from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos

def realizar_login_expresso(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Envia o usuário
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.element_to_be_clickable((By.ID, "usernameUserInput"))))

    clear(driver, (By.ID, "usernameUserInput"))
    send_keys(driver, (By.ID, "usernameUserInput"), os.getenv("usuario_Expresso"))

    # Envia a senha
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.element_to_be_clickable((By.ID, "password"))))

    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), os.getenv("senha_Expresso"))

    # Clica no botão de login
    click(driver, (By.XPATH, '//*[text()="Entrar"]'))

    # Verifica se o login foi realizado com sucesso
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e a senha e tente novamente."]'))))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        driver.quit()
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def consultar_vinculos_rhnet(cpf: str, driver) -> list:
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

def realizar_login_mdl(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema MDL (Modulação) usando as credenciais fornecidas.

    Args:
        driver (webdriver): Instância do WebDriver.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: True se o login foi realizado com sucesso, False caso contrário.

    Raises:
        Exception: Se ocorrer um erro ao realizar o login.
    """
    
    # Acessa a página de login
    driver.get("https://modulacao.educacao.go.gov.br")

    # Envia o usuário
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.element_to_be_clickable((By.ID, "txtLogin"))))

    clear(driver, (By.ID, "txtLogin"))
    send_keys(driver, (By.ID, "txtLogin"), os.getenv("usuario_Modulacao"))

    # Envia a senha
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.element_to_be_clickable((By.ID, "txtSenha"))))

    clear(driver, (By.ID, "txtSenha"))
    send_keys(driver, (By.ID, "txtSenha"), os.getenv("senha_Modulacao"))

    # Clica no botão de login
    driver.find_element(By.ID, 'btnLogon').click()

    # Verifica se o login foi realizado com sucesso. A modulação não mostra indicador de usuário/senha inválidos
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))))
    
    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Consultar Modulação Servidor"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Se o login falhou, lança exceção
    if exception:
        driver.quit()
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def baixar_modulacoes(vinculos: list, periodo: str, download_folder: str, driver) -> tuple:
    """
    Baixa as modulações dos vínculos fornecidos.
    """

    anos_encontrados = re.findall(r'\d{4}', str(periodo))
    
    if anos_encontrados:
        # Converte para inteiro para encontrar min e max com precisão
        anos_int = [int(a) for a in anos_encontrados]
        ano_ini = min(anos_int)
        ano_fim = max(anos_int)
    else:
        ano_ini = ano_fim = datetime.now().year

    # Inicializa o diretório de downloads   
    if not os.path.exists(download_folder): os.makedirs(download_folder)
    limpar_diretorio(download_folder)

    # Inicia o driver
    realizar_login_mdl(driver)

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()

    # Preenche o CPF
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(vinculos[0]['cpf'])
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()  # Remove o foco do campo de CPF para consultar

    # Inicializa o contador de modulações
    num_modulacoes_baixadas = 0

    # 4. Itera por cada ANO do período solicitado
    for ano in range(ano_ini, ano_fim + 1):
        # Data de referência para consulta (01/06 do ano em questão)
        data_referencia_str = f"01/06/{ano}"
        data_referencia_dt = datetime(ano, 6, 1)

        # Encontra qual vínculo da lista estava ativo nesta data
        vinculo_ativo = None
        for v in vinculos:
            v_inicio = datetime.strptime(v['data_inicio'], '%d/%m/%Y')
            # Se não tiver data fim, considera que está ativo até hoje
            v_fim = datetime.strptime(v['data_fim'], '%d/%m/%Y') if v.get('data_fim') else datetime.now()
            
            if v_inicio <= data_referencia_dt <= v_fim:
                vinculo_ativo = v
                break
        
        # Se encontrou um vínculo para aquele ano, realiza a exportação
        if vinculo_ativo:
            # Seleciona o vínculo no dropdown
            select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo_ativo['vinculo'])
            
            # Preenche a data de vigência
            campo_data = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
            campo_data.clear()
            campo_data.send_keys(data_referencia_str)
            
            # Consultar e Gerar PDF
            click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
            time.sleep(1) # Aguarda processamento da lista
            
            try:
                click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
                num_modulacoes_baixadas += 1
            except Exception:
                # Caso ocorra erro (ex: modal de "não encontrado"), tenta fechar e seguir
                logging.warning(f"Modulação não encontrada para o ano {ano}")
                if len(driver.find_elements(By.XPATH, '//*[@id="painelMensagem"]/div/div/input')) > 0:
                    click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))

    # 5. Finalização
    if num_modulacoes_baixadas == 0:
        return None, None

    # Aguarda os downloads
    while contar_arquivos(download_folder) < num_modulacoes_baixadas:
        time.sleep(1)

    # Junta os PDFs em um único arquivo
    nome_final = f"modulacao_{vinculos[0]['cpf'].replace('.','').replace('-','')}.pdf"
    output_path = os.path.join(download_folder, nome_final)
    juntar_pdfs(download_folder, output_path)

    return output_path, nome_final