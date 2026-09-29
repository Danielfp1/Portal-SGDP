# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import time

# Imports de tercejsonify, iros
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

# Imports locais
from app.config.requests import requests_session

from app.utils.selenium_utils import click_on_invisible_element, iniciar_chrome
from app.utils.expresso_utils import realizar_login
from selenium.webdriver.common.action_chains import ActionChains

from selenium.common.exceptions import TimeoutException, NoAlertPresentException
from app.utils.selenium_utils import click_on_invisible_element, switch_to_frame

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def cadastrar_ocorrencia_lp_rhnet_service(data):
    # Dados comuns ao servidor
    vinculo_id = data.get("vinculo_id")
    cpf_number = data.get("cpf")
    vinculo_folha = data.get("vinculo")
    lote = data.get("lote", [])

    # Se o usuário selecionou apenas 1, ele virá como uma lista de 1 item. 
    # O loop for tratará isso normalmente.
    if not lote:
        logging.error("Nenhuma ocorrência no lote para processamento.")
        return {'success': False, 'message': "Nenhuma ocorrência selecionada."}

    # 1. Inicia o Driver e Login uma única vez para todo o lote
    driver = iniciar_chrome()
    if not realizar_login(driver):
        logging.error("Login to RHnet failed.")
        driver.quit()
        return {'success': False, 'message': "Falha no login RHnet."}
    
    try:
        # Navegação inicial ao menu principal do RHNet
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        time.sleep(1)
        if not navigate_to_ocorrencias_servidor(driver):
            driver.quit()
            return {'success': False, 'message': "Falha na navegação inicial do RHNet."}

        resultados = []

        # 2. Loop para processar cada item do lote
        for item in lote:
            id_registro = item.get("id")
            sigla = item.get("sigla")
            tipo_de_ocorrencia = item.get("tipo_de_ocorrencia")
            data_inicio = item.get("data_inicio")
            qtd_meses = item.get("qtd_meses")
            
            # Dados opcionais (se existirem no item ou no root do data)
            diploma_legal = item.get("diploma_legal") or data.get("diploma_legal")
            num_opcional = item.get("numero_diploma") or data.get("numero_diploma")
            data_opcional = item.get("data_diploma") or data.get("data_diploma")
            data_publicacao = item.get("data_publicacao") or data.get("data_publicacao")
            orgao_destino = item.get("orgao_destino") or data.get("orgao_destino")
            observacao = item.get("observacao")


            if not data_inicio:
                resultados.append({"id": id_registro, "success": False, "message": "Data de início ausente"})
                continue

            # Parsing da data do item atual
            partes = data_inicio.split("/")
            dia_ini, mes_ini, ano_ini = partes[0], partes[1], partes[2]

            # Parsing data opcional
            if data_opcional:
                dia_opc, mes_opc, ano_opc = data_opcional.split("/")
            else:
                dia_opc = mes_opc = ano_opc = None

            success = False
            message = ""

            # 3. Seleção da função baseada na Sigla ou Tipo
            # Prioridade para Sigla, depois para o nome completo
            if sigla == "LP":
                success, message = fill_form_and_select_option_lp(
                    driver, cpf_number, vinculo_folha, qtd_meses=qtd_meses,
                    dia_ini=dia_ini, mes_ini=mes_ini, ano_ini=ano_ini,
                    num_opcional=num_opcional, dia_opcional=dia_opc, mes_opcional=mes_opc, ano_opcional=ano_opc,
                    data_publicacao=data_publicacao, observacao=observacao
                )
            elif sigla == "LAC":
                success, message = fill_form_and_select_option_lac(
                    driver, cpf_number, vinculo_folha, qtd_meses=qtd_meses,
                    dia_ini=dia_ini, mes_ini=mes_ini, ano_ini=ano_ini,
                    num_opcional=num_opcional, dia_opcional=dia_opc, mes_opcional=mes_opc, ano_opcional=ano_opc,
                    data_publicacao=data_publicacao, observacao=observacao
                )
            elif "Disposição" in str(tipo_de_ocorrencia):
                # Exemplo para funções específicas por nome
                success, message = fill_form_and_select_option_disp(driver, cpf_number, vinculo_folha, ...)
            
            # 4. Se gravou com sucesso no RHnet, atualiza o banco via API
            if success:
                try:
                    requests_session.post(
                        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/confirmar_gravacao_rhnet",
                        json={"id": id_registro}
                    )
                except Exception as e:
                    logging.error(f"Erro ao confirmar gravação do ID {id_registro}: {e}")

            resultados.append({"id": id_registro, "success": success, "message": message})

        driver.quit()

        # Analisa os resultados do lote
        falhas = [r for r in resultados if not r["success"]]
        if falhas:
            return {
                'success': True, 
                'message': f"Processamento concluído com ressalvas. Sucesso: {len(resultados)-len(falhas)} | Falha: {len(falhas)}",
                'detalhes': resultados
            }

        return {'success': True, 'message': "Lote processado com sucesso no RHnet!"}

    except Exception as e:
        if driver: driver.quit()
        logging.error(f"Erro crítico no lote: {str(e)}")
        return {'success': False, 'message': f"Erro interno: {str(e)}"}

def navigate_to_ocorrencias_servidor(driver):
    """Navigate to the 'Consultar Ficha Financeira' page"""
    try:
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))

    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def fill_form_and_select_option_lp(driver, cpf_number, vinculo, qtd_meses, dia_ini, mes_ini, ano_ini,
        num_opcional=None, dia_opcional=None, mes_opcional=None, ano_opcional=None,
        data_publicacao=None, observacao=None,
        processo=None, portaria=None, tipo_aposentadoria=None
    ):
    try:
        # GARANTE QUE COMEÇA DO TOPO (importante para o loop)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        tipo_ocorr = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, 'consultarTO'))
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
        buscar_registro.send_keys("65")

        # time.sleep(1)# 65

        xpath_botao = "//table//td[1]//input[contains(@onclick, 'setarDescricao') and contains(@onclick, '65')]"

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

        xpath_botao_ok = "//form/center/input"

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
            EC.presence_of_element_located((By.NAME, "ok"))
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
                EC.presence_of_element_located((By.XPATH, '/html/body/center[2]/form/input[5]'))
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
        data_dia_value = dia_ini
        data_mes_value = str(int(mes_ini) + 1).zfill(2)
        data_ano_value = ano_ini

        data_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataInicioDia"))
        )
        data_dia.clear()
        data_dia.send_keys(data_dia_value)

        data_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataInicioMes"))
        )
        data_mes.clear()
        data_mes.send_keys(data_mes_value)

        data_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataInicioAno"))
        )
        data_ano.clear()
        data_ano.send_keys(data_ano_value)

        # Preencher o campo 

        # orgao_lotacao = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.NAME, "orrhCodg"))
        # )
        # orgao_lotacao.clear()
        # orgao_lotacao.send_keys("575")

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

def fill_form_and_select_option_disp():
    pass

def fill_form_and_select_option_averb():
    pass

def fill_form_and_select_option_lac():
    pass

def fill_form_and_select_option_lip():
    pass

def fill_form_and_select_option_lma():
    pass

def fill_form_and_select_option_lmb():
    pass

def fill_form_and_select_option_mand():
    pass