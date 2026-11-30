# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports locais
import calendar
from datetime import datetime, timedelta
from lib2to3.pgen2 import driver
import time
import logging
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear
from app.utils.log_utils import registrar_log

# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

def incluir_rhnet (data): 
    
    with iniciar_chrome() as driver:

        try:
            # Acessar o sistema Expresso
            realizar_login_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

            # Acessar o sistema RHNet
            acessar_rhnet(driver)

            for processo in data['data']:
                if(processo['respostaRhnet'] and "sucesso" in processo['respostaRhnet']):
                    continue
                
                for vinculo in processo['vinculos']:
                    
                    try:
                        hoje = datetime.now()
                        dia_atual = hoje.day
                        
                        if dia_atual > 20:
                            # Último dia do mês atual
                            ultimo_dia = calendar.monthrange(hoje.year, hoje.month)[1]
                            data_preencher = datetime(hoje.year, hoje.month, ultimo_dia)
                            ref_pagamento = f"{hoje.month+1}{hoje.year if hoje.year < 12 else hoje.year + 1}"
                        else:
                            # Último dia do mês anterior
                            primeiro_dia_mes_atual = datetime(hoje.year, hoje.month, 1)
                            ultimo_dia_mes_anterior = primeiro_dia_mes_atual - timedelta(days=1)
                            data_preencher = ultimo_dia_mes_anterior
                            ref_pagamento = f"{hoje.month}{hoje.year}"

                        # se não for de 40% procura ocorrencia existente pra poder finalizar
                        if processo['porcentagem'] != "40%":
                            # Busca as ocorrências do vinculo
                            ocorrencia = buscar_ocorrencias_por_valor(driver, processo['cpf'], vinculo['vinculo'], Tipo_de_Ocorrencia=f"Gratificação de Formação Avançada - 40%", Data_de_Termino='-', Data_de_Invalidacao="-")
                            
                            # Verifica se foi encontrado caso sim finaliza a ocorrência
                            if ocorrencia:
                                # Pega sempre a ocorrência na posição [0] já que só deve existir uma dessa no sistema
                                click(driver, (By.XPATH, f'//input[@type="radio" and @value="{ocorrencia[0]['Identificador']}"]'))
                                click(driver, (By.NAME, "Alterar"))
                                driver.switch_to.window(driver.window_handles[-1])
                                
                                # Formata os valores
                                dia = data_preencher.strftime("%d")  # DD
                                mes = data_preencher.strftime("%m")  # MM
                                ano = data_preencher.strftime("%Y")  # AAAA
                                
                                # Preenche os campos com a data de fim
                                send_keys(driver, (By.NAME, "diaFimPagamento"), dia)
                                send_keys(driver, (By.NAME, "mesFimPagamento"), mes)
                                send_keys(driver, (By.NAME, "anoFimPagamento"), ano)
                                
                                # Concatena o histórico com a justificativa de finalização
                                textarea = driver.find_element(By.NAME, "historico")
                                texto_atual = textarea.get_attribute("value")
                                texto_final = f"{texto_atual}\nOcorrência finalizada para inclusão de gratificação nova, a nível de doutorado. ({processo['processo']})"
                                textarea.clear()
                                textarea.send_keys(texto_final)
                                
                                # Verifica se o diploma legal já está preenchido, se não estiver preenche
                                if driver.find_element(By.NAME, "numDiplomaLegal").text == "":
                                    # Seleciona o Diploma legal
                                    click(driver, (By.XPATH, '//input[@name="browser1" and not(@disabled)]'))
                                    driver.switch_to.window(driver.window_handles[-1])
                                    click(driver, (By.XPATH, f'//input[@value="codg_58"]'))
                                    click(driver, (By.XPATH, '//input[@value="ok"]'))
                                    driver.switch_to.window(driver.window_handles[-1])
                                    driver.switch_to.default_content()
                                    
                                    # Preenche o campo com o número do processo
                                    driver.find_element(By.NAME, "numDiplomaLegal").clear()
                                    driver.find_element(By.NAME, "numDiplomaLegal").send_keys(processo["processo"])

                                    # Preenche a data (dia, mês e ano)
                                    driver.find_element(By.NAME, "diaDL").clear()
                                    driver.find_element(By.NAME, "diaDL").send_keys(hoje.strftime("%d"))  # dd
                                    driver.find_element(By.NAME, "mesDL").clear()
                                    driver.find_element(By.NAME, "mesDL").send_keys(hoje.strftime("%m"))  # mm
                                    driver.find_element(By.NAME, "anoDL").clear()
                                    driver.find_element(By.NAME, "anoDL").send_keys(hoje.strftime("%Y"))  # yyyy

                                click(driver, (By.NAME, "OK"))
                                WebDriverWait(driver, 10).until(EC.alert_is_present())
                                if alert_is_present(driver):
                                    alerta = driver.switch_to.alert
                                    if alerta.text != "Ocorrência de pagamentos e deduções especiais alterada com sucesso!":
                                        raise Exception(alerta.text)
                                    else:
                                        alerta.accept()
                                        
                            codigo = "651"

                        else:
                            codigo = "650"
                            
                        # Garante que está na janela principal
                        driver.switch_to.window(driver.window_handles[0])
                        driver.switch_to.default_content()

                        # Seleciona a opção no menu
                        switch_to_frame(driver, (By.NAME, "principal"))
                        click_on_invisible_element(driver, ((By.XPATH, '//div[text()="Pagamento Especial"]')))
                        
                        # Seleciona a ocorrência
                        click(driver, (By.NAME, "browser1"))
                        driver.switch_to.window(driver.window_handles[-1])
                        click(driver, (By.XPATH, f'//input[@value="{codigo}"]'))
                        click(driver, (By.XPATH, '//input[@value="OK"]'))
                        driver.switch_to.window(driver.window_handles[0])

                        # Insere o CPF do servidor
                        switch_to_frame(driver, (By.NAME, "principal"))
                        time.sleep(1)
                        send_keys(driver, (By.NAME, "CPF"), processo['cpf'].replace(".", "").replace("-", ""), check_value=False)
                        time.sleep(1)

                        click(driver, (By.XPATH, '//input[@value="Incluir"]'))
                        
                        # Localiza o select (por id, nome, xpath, etc.)
                        select_element = driver.find_element(By.NAME, "txtStatusVinculo")

                        try:
                            # Verifica se está habilitado
                            if select_element.is_enabled():
                                select = Select(select_element)
                                select.select_by_value("S")
                        except:
                            # Localiza o select (por id, nome, xpath, etc.)
                            select_element = driver.find_element(By.NAME, "txtStatusVinculoAux")
                            # Verifica se está habilitado
                            if select_element.is_enabled():
                                select = Select(select_element)
                                select.select_by_value("S")

                        # Busca o vinculo desejado
                        select_element = WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.NAME, "codVinculo"))
                        )
                        
                        script = f"""try {{
                                var select = arguments[0];
                                var option = select.querySelector('option[value="{vinculo['vinculo']}"]');
                                
                                if (option) {{
                                    select.value = "{vinculo['vinculo']}";
                                    // Dispara todos os eventos relevantes
                                    var events = ['change', 'input', 'click'];
                                    events.forEach(function(eventType) {{
                                        var event = new Event(eventType, {{ bubbles: true }});
                                        select.dispatchEvent(event);
                                    }});
                                    return true;
                                }}
                                return false;
                            }} catch (e) {{
                                return false;
                            }}
                        """

                        # Passa o elemento como argumento para garantir o escopo correto
                        success = driver.execute_script(script, select_element)
                        if not success:
                            raise Exception(f"Vínculo {vinculo['vinculo']} não encontrado nas opções")
                        
                        time.sleep(2)
                        
                        # Seleciona o diploma legal 
                        click(driver, (By.XPATH, '//input[@name="browser1" and not(@disabled)]'))
                        driver.switch_to.window(driver.window_handles[-1])
                        time.sleep(1)
                        click(driver, (By.XPATH, f'//input[@value="codg_58"]'))
                        click(driver, (By.XPATH, '//input[@value="ok"]'))
                        driver.switch_to.window(driver.window_handles[0])
                        switch_to_frame(driver, (By.NAME, "principal"))

                        # Preenche o diploma legal
                        driver.find_element(By.NAME, "numDiplomaLegal").clear()
                        driver.find_element(By.NAME, "numDiplomaLegal").send_keys(processo["processo"])
                        
                        # Preenche o histórico
                        driver.find_element(By.NAME, "historico").clear()
                        if processo['historico'] is None:
                            raise Exception("Histórico RHNet vazio")
                        driver.find_element(By.NAME, "historico").send_keys(processo["historico"])

                        # Preenche a data (dia, mês e ano)
                        driver.find_element(By.NAME, "diaDL").clear()
                        driver.find_element(By.NAME, "diaDL").send_keys(hoje.strftime("%d"))  # dd

                        driver.find_element(By.NAME, "mesDL").clear()
                        driver.find_element(By.NAME, "mesDL").send_keys(hoje.strftime("%m"))  # mm

                        driver.find_element(By.NAME, "anoDL").clear()
                        driver.find_element(By.NAME, "anoDL").send_keys(hoje.strftime("%Y"))  # yyyy

                        # Clica no botão OK - versão mais robusta
                        driver.find_element(By.XPATH, "//input[@value='OK']").click()
                        
                        # Aguarda o alerta aparecer e captura a mensagem
                        WebDriverWait(driver, 10).until(EC.alert_is_present())
                        if alert_is_present(driver):
                                    alerta = driver.switch_to.alert
                                    resposta = alerta.text
                                    alerta.accept()
                        
                        if not("sucesso" in resposta):
                            # Garante que está na janela principal
                            driver.switch_to.window(driver.window_handles[0])
                            driver.switch_to.default_content()

                            # Seleciona a opção no menu
                            switch_to_frame(driver, (By.NAME, "principal"))
                            click_on_invisible_element(driver, ((By.XPATH, '//div[text()="Pagamento Especial"]')))
                            
                        # Atualiza o registro com a resposta do alerta
                        continuar = atualizar_registro(processo['id'], processo['processo'], resposta, ref_pagamento=ref_pagamento)
                        
                        if not continuar:
                            return {"status": "error", "message": "Erro ao atualizar registro na API"}
                        
                        resposta = ""
                        continue

                    except Exception as e:
                        # Se der erro, atualizar o registro com o respectivo erro
                        atualizar_registro(processo['id'], processo['processo'], str(e))
                        continue
                    
        except Exception as e:
            # Se der erro, registrar o erro no log
            return {"status": "error", "message": str(e)}
                                               
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}

def atualizar_registro(id: str, processo: str, resposta_rhnet: str, ref_pagamento: str = None):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_rhnet": resposta_rhnet,
            "automacao": "rhnet",
            "ref_pagamento": ref_pagamento
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log 
        if "sucesso" in resposta_rhnet:
            registrar_log('info', f'Foi incluido a ocorrência de gratificação de formação avançada do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        return False