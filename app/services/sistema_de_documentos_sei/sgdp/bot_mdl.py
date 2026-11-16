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
from app.config.socketio import socketio
from selenium.common.exceptions import TimeoutException

# Imports locais
from app.utils.selenium_utils import clear, select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome
#from app.utils.expresso_utils import realizar_login as realizar_login_expresso
#from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos

from app.utils.mdl_utils import realizar_login as realizar_login_mdl_utils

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
    click(driver, (By.ID, "sign-in-button"))

    WebDriverWait(driver, 30).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))))

    if len(driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')) > 0:
        # Encontra o container de texto rolável e rola até o final (scrollTop = scrollHeight)
        try:
            driver.execute_script("""
                const scrollableDiv = document.querySelector('.texto-termos');
                if (scrollableDiv) {
                    scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                }
            """)
            time.sleep(1) # Pequena pausa para garantir que o evento de scroll seja processado
        except Exception as e:
            print(f"Erro ao rolar os termos de uso: {e}")

        # Clica no botão de acordo
        click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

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

def realizar_login_portal_antigo(driver, exception: bool = True, socket: bool = True, goias_prev: bool = False) -> bool:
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
    driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

    # Envia o usuário
    clear(driver, (By.ID, "username"))
    send_keys(driver, (By.ID, "username"), os.getenv("usuario_Expresso"))

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), os.getenv("senha_Expresso"))

    # Clica no botão de login
    click(driver, (By.NAME, 'submit'))

    # ---------------------------------------------------------
    # NOVO: Tratamento do Modal Intermitente de Boas-Vindas
    # ---------------------------------------------------------
    try:
        # Aguarda até 3 segundos para ver se o botão "Pular" aparece
        pular_btn = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.XPATH, "//a[contains(@class, 'introjs-skipbutton')]"))
        )
        pular_btn.click()
    except TimeoutException:
        # Se o botão não aparecer no tempo determinado, apenas ignora e segue a vida
        pass
    # ---------------------------------------------------------

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:
        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        # Assumindo que 'socketio' está importado ou acessível no seu contexto real
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})
    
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

    try:
        WebDriverWait(driver, 10).until(EC.any_of(
            EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))))
    except Exception:
        pass # Ignora o timeout, a validação real será feita abaixo
    
    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Consultar Modulação Servidor"]')) > 0:
        return True
    
    # # Se o login falhou, lança exceção com a tag LOGIN_FAILED
    # if exception:
    #     driver.quit()
    #     raise Exception("LOGIN_FAILED: Credenciais inválidas para Modulação/Expresso.")
    
    # return False

    # Verifica se o login foi realizado com sucesso. A modulação não mostra indicador de usuário/senha inválidos
    try:
        driver.find_element(By.XPATH, '//*[text()="Consultar Modulação Servidor"]')
        return True
    
    # Se não encontrou o elemento, o login falhou
    except:

        # Envia mensagem de erro para o frontend de acordo com a flag socket
        if socket:
            socketio.emit('login_error', {'sistema': 'Modulacao', 'message': 'Tempo de espera excedido.'})

        # Se o login falhou, lança exceção
        if exception:
            raise Exception("Erro ao realizar login no sistema Expresso.")
        
        driver.quit()
        
        # Retorna False se o login falhou
        return False

def baixar_modulacoes(vinculos: list, periodo: str, download_folder: str, driver) -> tuple:
    """
    Baixa as modulações dos vínculos fornecidos, consultando Janeiro e Dezembro de cada ano.
    Inclui tratamento anti-travamento para erros ASP.NET e race conditions.
    """
    anos_encontrados = re.findall(r'\d{4}', str(periodo))
    
    if anos_encontrados:
        anos_int = [int(a) for a in anos_encontrados]
        ano_ini = min(anos_int)
        ano_fim = max(anos_int)
    else:
        ano_ini = ano_fim = datetime.now().year

    if not os.path.exists(download_folder): 
        os.makedirs(download_folder)
    limpar_diretorio(download_folder)

    realizar_login_mdl(driver)
    # realizar_login_mdl_utils(driver)

    # Navegação inicial
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()

    # Preenche o CPF (comum a todos)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(vinculos[0]['cpf'])
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()

    num_modulacoes_baixadas = 0

    # 1. Itera por cada ANO do período solicitado
    for ano in range(ano_ini, ano_fim + 1):
        
        # 2. Itera pelas duas datas de referência por ano
        for mes_ref in ["01/01", "01/12"]:
            data_referencia_str = f"{mes_ref}/{ano}"
            data_referencia_dt = datetime.strptime(data_referencia_str, '%d/%m/%Y')

            # 3. Encontra qual vínculo estava ativo nesta data específica
            vinculo_ativo = None
            for v in vinculos:
                v_inicio = datetime.strptime(v['data_inicio'], '%d/%m/%Y')
                v_fim = datetime.strptime(v['data_fim'], '%d/%m/%Y') if v.get('data_fim') else datetime.now()
                
                if v_inicio <= data_referencia_dt <= v_fim:
                    vinculo_ativo = v
                    break
            
            if vinculo_ativo:
                # Seleciona o vínculo no dropdown
                select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo_ativo['vinculo'])
                
                # Preenche a data de vigência com tratamento para StaleElementReferenceException
                while True:
                    try:
                        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
                        break
                    except StaleElementReferenceException:
                        pass
                
                clear(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'))
                send_keys(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'), data_referencia_str)
                
                click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
                time.sleep(1) # Aguarda a tabela carregar ou o modal aparecer

                try:
                    # Verifica se o botão de gerar PDF apareceu
                    btn_gerar = driver.find_elements(By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF')
                    
                    if btn_gerar:
                        # 1. Respiro para evitar que o servidor trave o arquivo (Race Condition)
                        time.sleep(0.5)
                        click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
                        
                        # 2. Aguarda a resposta do servidor e verifica a tela de erro ASP.NET
                        time.sleep(1)
                        erros_servidor = driver.find_elements(By.XPATH, "//*[contains(text(), 'Server Error in') or contains(text(), 'Nullable object must have a value') or contains(text(), 'being used by another process')]")
                        
                        if erros_servidor:
                            logging.warning(f"Erro do servidor ASP.NET detectado para {data_referencia_str}. Recuperando sessão...")
                            driver.back()
                            time.sleep(1)
                            continue # Pula para o próximo intervalo sem incrementar o contador

                        # 3. Só incrementa se o clique passou sem erros do servidor
                        num_modulacoes_baixadas += 1
                        logging.info(f"Modulação baixada: {data_referencia_str}")
                    else:
                        # Se não achou o botão, tenta fechar o modal de "Não encontrado"
                        if len(driver.find_elements(By.XPATH, '//*[@id="painelMensagem"]/div/div/input')) > 0:
                            click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                            
                except ElementClickInterceptedException:
                    # Se o clique foi interceptado, geralmente é o modal de "Nenhuma lotação/resumo encontrada"
                    try:
                        click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                    except Exception:
                        pass
                    continue
                except Exception as e:
                    logging.warning(f"Erro inesperado ao processar {data_referencia_str}: {str(e)}")
                    continue

    # 4. Finalização com Timeout de Segurança (Evita loop infinito em falhas silenciosas de download)
    if num_modulacoes_baixadas == 0:
        return None, None

    timeout_start = time.time()
    timeout_seconds = num_modulacoes_baixadas * 25 # 25 segundos de tolerância máxima por arquivo

    while True:
        num_baixados = contar_arquivos(download_folder)
        if num_baixados >= num_modulacoes_baixadas:
            break
        if time.time() - timeout_start > timeout_seconds:
            logging.warning(f"Timeout no download. Esperados: {num_modulacoes_baixadas}, Baixados: {num_baixados}")
            break
        time.sleep(1)

    time.sleep(2) # Pausa de segurança final para garantir que o arquivo temporário (.crdownload) foi finalizado

    nome_final = f"modulacao_{vinculos[0]['cpf'].replace('.','').replace('-','')}.pdf"
    output_path = os.path.join(download_folder, nome_final)
    juntar_pdfs(download_folder, output_path)

    return output_path, nome_final