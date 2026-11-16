import logging
import time
import os

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException, NoAlertPresentException
from app.utils.selenium_utils import click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input, clear
from selenium.webdriver.common.alert import Alert

from selenium import webdriver
from app.config.socketio import socketio

# def realizar_login_rhn(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
#     # Acessa a página de login
#     driver.get("https://aplicacoes.expresso.go.gov.br/")

#     time.sleep(2)

#     # Verifica se já estava logado
#     if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

#         # Retorna True se o login foi realizado com sucesso
#         return True
    
#     usuario = os.getenv("usuario_Expresso")
#     senha = os.getenv("senha_Expresso")

#     # Envia o usuário
#     clear(driver, (By.ID, "usernameUserInput"))
#     send_keys(driver, (By.ID, "usernameUserInput"), usuario)

#     # Envia a senha
#     clear(driver, (By.ID, "password"))
#     send_keys(driver, (By.ID, "password"), senha)

#     # Clica no botão de login
#     click(driver, (By.ID, "sign-in-button"))

#     # Verifica se o login foi realizado com sucesso
#     WebDriverWait(driver, 15).until(EC.any_of(
#         EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
#         EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e a senha e tente novamente."]'))))

#     # Verifica se o login foi realizado com sucesso
#     if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

#         # Retorna True se o login foi realizado com sucesso
#         return True
    
#     # Envia mensagem de erro para o frontend de acordo com a flag socket
#     if socket:
#         socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

#     # Se o login falhou, lança exceção
#     if exception:
#         raise Exception("Erro ao realizar login no sistema Expresso.")
    
#     # Retorna False se o login falhou
#     return False

def realizar_login_rhn(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Espera a página carregar: ou já está logado, ou aparece o campo de usuário
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.ID, "usernameUserInput"))))

    # Verifica se já estava logado
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    usuario = os.getenv("usuario_Expresso")
    senha = os.getenv("senha_Expresso")

    # Envia o usuário
    clear(driver, (By.ID, "usernameUserInput"))
    send_keys(driver, (By.ID, "usernameUserInput"), usuario)

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), senha)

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

    # Espera o "Sistema de Frequência" aparecer após o login (ou a mensagem de falha)
    WebDriverWait(driver, 30).until(EC.any_of(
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
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def automate_RHnet(processo, cpf_number, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=None,):
    """Automates RHnet, downloads files to a temp dir, and returns its path."""
    try:
        if not realizar_login_rhn(driver):
            logging.error("Login to RHnet failed.")
            return {'success': False, 'message': "Falha no login do RHNet (Expresso)."}
        
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        
        time.sleep(1)

        if not navigate_to_ocorrencias_servidor(driver):
            logging.error("Navigation to 'Consultar Ficha Financeira' failed.")
            return {'success': False, 'message': "Falha na navegação RHNet."}
        
        success, message = fill_form_and_select_option(
            driver, cpf_number, processo, vinculo, 
            tipo_aposentadoria, portaria, data_publicacao, mes, ano
        )

        return {
            'success': success, 
            'message': message # Aqui virá "Sucesso", "Folha bloqueada" ou "CPF inválido ou sem acesso"
        }

    except Exception as e:
        logging.error(f"An unexpected error occurred during RHnet automation: {e}")
        return {'success': False, 'message': str(e)}
    finally:
        print("End RHNet exec")

def navigate_to_ocorrencias_servidor(driver):
    """Navigate to the 'Consultar Ficha Financeira' page"""
    try:
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Cadastro Funcional"]'))

    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def fill_form_and_select_option(driver, cpf_number, processo, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, option_index=1):
    """Fill the form and select an option from the dropdown"""
    try:

        # tipo_ocorr = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, '/html/body/center[2]/form/table/tbody/tr[1]/td[2]/input[2]'))
        # )

        tipo_ocorr = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, 'browser1'))
        )

        tipo_ocorr.click()

        janela_original = driver.current_window_handle

        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()

        # buscar_registro = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, '/html/body/form/div/div[1]/input'))
        # )

        buscar_registro = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "filtroGridRh"))
        )
        buscar_registro.clear()
        buscar_registro.send_keys("1136")

        # time.sleep(1)# 1136

        xpath_botao = "//table//td[1]//input[contains(@onclick, 'setarDescricao') and contains(@onclick, '1136')]"

        # 3. Espera o botão estar clicável
        botao = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, xpath_botao))
        )

        try:
            botao.click()
            print("Clique normal realizado com sucesso.")
        except Exception as e:
            print(f"Clique normal falhou, tentando via JS: {e}")
            driver.execute_script("arguments[0].click();", botao)

        xpath_botao_ok = '//*[@id="buttonSim"]'

        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, xpath_botao_ok))
        )

        botao_ok.click()

        # Retorna para a página de consulta
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        cpf = cpf_number

        preencher_cpf = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "CPF"))
        )
        preencher_cpf.clear()
        preencher_cpf.send_keys(cpf)

        botao_incluir = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "Consultar"))
        )
        botao_incluir.click()

        # Clica em aceitar o alerta que aparecer
        try:
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio de folha
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Verifica erro de CPF ou Acesso (NOVA CONDIÇÃO)
            elif "CPF inexistente ou Usuário não pode acessar dados desse CPF" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
            
            elif "O CPF digitado não está associado a nenhum servidor" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
        
            elif "Certifique-se que a ocorrência de Cessão foi invalidada antes de continuar. Se não, cancele esta ocorrência e proceda com a invalidação." in texto_alerta:
                alert.accept()
                # return False, "Cessão não invalidada"
            # 5. Aceita qualquer outro alerta genérico
            else:
                alert.accept()
                print("Alerta genérico aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        # while option_index is not None: # /html/body/form/center/table[1]/tbody/tr[4]/td[2]/select
        try:
            dropdown_menu = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/form/center/table[1]/tbody/tr[4]/td[2]/select'))
            )
            select = Select(dropdown_menu)
            
            # Converte o vínculo para string e limpa espaços
            alvo = str(vinculo).strip()
            encontrado = False

            for option in select.options:
                # Verifica se o ID do vínculo está no texto da opção
                if alvo in option.text:
                    select.select_by_visible_text(option.text)
                    print(f"Vínculo {alvo} selecionado com sucesso.")

                    # Clica em aceitar o alerta que aparecer
                    try:
                        # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
                        WebDriverWait(driver, 3).until(EC.alert_is_present())
                        
                        # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
                        alert = driver.switch_to.alert
                        texto_alerta = alert.text
                        print(f"Alerta detectado: {texto_alerta}")

                        # 3. Verifica a mensagem de bloqueio
                        if "Folha processada bloqueada" in texto_alerta:
                            alert.accept()
                            return False, "Folha bloqueada"
                        
                        # 4. Aceita qualquer outro alerta que aparecer
                        alert.accept()
                        print("Alerta aceito.")

                    except (NoAlertPresentException, TimeoutException):
                        # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
                        print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
                        pass

                    encontrado = True
                    break
            
            if not encontrado:
                # Botão OK (incluir ocorrência)
                botao_cancelar = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "Cancelar"))
                )
                botao_cancelar.click()
                print(f"Vínculo {alvo} não encontrado no dropdown.")
                return False, "Vínculo não encontrado"

        except Exception as e:
            logging.error(f"Erro ao selecionar o vínculo no dropdown: {e}")
            return False, "Erro no dropdown"

        # Preencher o campo Data de Início
        data_dia_value = "01"
        data_mes_value = str(int(mes) + 1).zfill(2)
        data_ano_value = ano

        data_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "diaInicio"))
        )
        data_dia.clear()
        data_dia.send_keys(data_dia_value)

        data_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "mesInicio"))
        )
        data_mes.clear()
        data_mes.send_keys(data_mes_value)

        data_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "anoInicio"))
        )
        data_ano.clear()
        data_ano.send_keys(data_ano_value)

        # Preencher o campo 

        orgao_lotacao = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "orrhCodg"))
        )
        orgao_lotacao.clear()
        orgao_lotacao.send_keys("575")

        # Clicar no botão e selecionar Unidade Administrativa de Exercício
        # ua_button = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, "browserUndAdm"))
        # )

        # ua_button.click()

        try:
            # Tenta localizar pelo atributo NAME corretamente
            ua_button = WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.NAME, "browserUndAdm"))
            )
            
            # Rola até o elemento para garantir que ele não esteja coberto
            driver.execute_script("arguments[0].scrollIntoView(true);", ua_button)
            
            # Tenta o clique normal
            ua_button.click()
            time.sleep(0.5)
            ua_button.click()
            print("Botão clicado com sucesso via Selenium.")

        except Exception as e:
            print(f"Clique normal falhou ou elemento não encontrado: {e}")
            # Fallback: Localiza via XPath e clica via JavaScript
            try:
                ua_button_js = driver.find_element(By.XPATH, "//input[@name='browserUndAdm']")
                driver.execute_script("arguments[0].click();", ua_button_js)
                print("Botão clicado com sucesso via JavaScript.")
            except Exception as js_e:
                print(f"Falha crítica ao tentar clicar no botão: {js_e}")

        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()

        ua_modal_desc = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "filtroGridRh"))
        )
        ua_modal_desc.clear()
        ua_modal_desc.send_keys("18468")

        # xpath_botao = "//table//td[1]//input[contains(@onclick, 'setarDescricao') and contains(@onclick, '18468')]"
        xpath_botao = "//input[@type='radio' and contains(@onclick, 'setaSelRegistro') and contains(@onclick, '18468')]"
        # 3. Espera o botão estar clicável
        botao = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, xpath_botao))
        )

        try:
            # 1. Espera o rádio button estar presente e clicável
            botao = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable((By.XPATH, xpath_botao))
            )
            
            # 2. Tenta o clique via Selenium
            botao.click()
            print("Radio button '18468' selecionado com sucesso.")

        except Exception as e:
            print(f"Clique normal falhou, tentando via JavaScript: {e}")
            # 3. Fallback via JS (mais seguro para radio buttons em tabelas do SEI/RHNet)
            try:
                botao_js = driver.find_element(By.XPATH, xpath_botao)
                driver.execute_script("arguments[0].click();", botao_js)
                print("Radio button selecionado via JS.")
            except Exception as e_js:
                print(f"Erro crítico ao localizar rádio button: {e_js}")

        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, "/html/body/form/center/input[1]"))
        )

        botao_ok.click()

        # Retorna para a página de ocorrência
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Diploma Legal
        diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codigoDiplomaLegal"))
        )
        diploma_legal.clear()
        diploma_legal.send_keys("8")

        # Número
        num_diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "numDiplomaLegal"))
        )

        num_diploma_legal.clear()
        num_diploma_legal.send_keys(portaria)

        # Data
        data_publicacao

        # 2. Splitting data_publicacao (format "dd/mm/yyyy")
        portaria_dia_value = ""
        portaria_mes_value = ""
        portaria_ano_value = ""

        if data_publicacao and "/" in data_publicacao:
            parts = data_publicacao.split("/")
            if len(parts) == 3:
                portaria_dia_value = parts[0]
                portaria_mes_value = parts[1]
                portaria_ano_value = parts[2]

        data_portaria_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "diaDL"))
        )
        data_portaria_dia.clear()
        data_portaria_dia.send_keys(portaria_dia_value)

        data_portaria_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "mesDL"))
        )
        data_portaria_mes.clear()
        data_portaria_mes.send_keys(portaria_mes_value)

        data_portaria_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "anoDL"))
        )
        data_portaria_ano.clear()
        data_portaria_ano.send_keys(portaria_ano_value)

        # Histórico
        txt_historico = (
            f"PORTARIA: {portaria} - {data_publicacao}\n"
            f"DATA APOSENTADORIA: {data_publicacao}\n"
            f"Nº PROC: {processo}\n"
            f"TIPO DE APOSENTADORIA: {tipo_aposentadoria}"
        )

        texto_historico = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "historico"))
        )
        texto_historico.clear()
        texto_historico.send_keys(txt_historico)

        # Botão OK (incluir ocorrência)
        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "OK"))
        )

        botao_ok.click()

        # Clica em aceitar o alerta que aparecer
        try:
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Aceita qualquer outro alerta que aparecer
            alert.accept()
            print("Alerta aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        try:
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Aceita qualquer outro alerta que aparecer
            alert.accept()
            print("Alerta aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        return True, "Sucesso"

    except Exception as e:
        logging.error(f"Erro na automação: {e}")
        return False, str(e)