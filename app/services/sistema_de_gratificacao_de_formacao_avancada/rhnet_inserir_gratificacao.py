# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports locais
import calendar
from datetime import datetime, timedelta
import time
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.expresso_utils import realizar_login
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

        # Acessar o sistema Expresso
        realizar_login(driver)

        # Acessar o sistema RHNet
        acessar_rhnet(driver)

        for processo in data['data']:
            for vinculo in processo['vinculos']:
                # se não for de 40% procura ocorrencia existente pra poder finalizar
                if processo['porcentagem'] != "40%":
                    ocorrencia = buscar_ocorrencias_por_valor(driver, processo['cpf'], vinculo['vinculo'], Tipo_de_Ocorrencia=f"Gratificação de Formação Avançada - 40%", Data_de_Invalidacao="-")
                    if ocorrencia:
                        # Pega sempre a ocorrência na posição [0] já que só deve existir uma dessa no sistema
                        click(driver, (By.XPATH, f'//input[@type="radio" and @value="{ocorrencia[0]['Identificador']}"]'))
                        click(driver, (By.NAME, "Alterar"))
                        driver.switch_to.window(driver.window_handles[-1])
                        
                        hoje = datetime.now()
                        dia_atual = hoje.day
                        
                        if dia_atual > 20:
                            # Último dia do mês atual
                            ultimo_dia = calendar.monthrange(hoje.year, hoje.month)[1]
                            data_preencher = datetime(hoje.year, hoje.month, ultimo_dia)
                        else:
                            # Último dia do mês anterior
                            primeiro_dia_mes_atual = datetime(hoje.year, hoje.month, 1)
                            ultimo_dia_mes_anterior = primeiro_dia_mes_atual - timedelta(days=1)
                            data_preencher = ultimo_dia_mes_anterior
                        
                        # Formata os valores
                        dia = data_preencher.strftime("%d")  # DD
                        mes = data_preencher.strftime("%m")  # MM
                        ano = data_preencher.strftime("%Y")  # AAAA
                        
                        # Preenche os campos com a data de fim
                        # send_keys(driver, (By.NAME, "diaFimPagamento"), dia)
                        # send_keys(driver, (By.NAME, "mesFimPagamento"), mes)
                        # send_keys(driver, (By.NAME, "anoFimPagamento"), ano)
                        
                        # Concatena a justificação e finaliza
                        textarea = driver.find_element(By.NAME, "historico")
                        texto_atual = textarea.get_attribute("value")
                        texto_final = f"{texto_atual}\nOcorrência finalizada para inclusão de gratificação nova, a nível de doutorado. ({processo['processo']})"
                        
                        # textarea.clear()
                        # textarea.send_keys(texto_final)
                        click(driver, (By.NAME, "OK"))
                        if alert_is_present(driver):
                            alerta = driver.switch_to.alert
                            if alerta.text != "Ocorrência de pagamentos e deduções especiais alterada com sucesso!":
                                raise Exception(alerta.text)
                            else:
                                alerta.accept()
                                
                        codigo = "651"
                else:
                    codigo = "650"
                    
                # Lógica para inclusão no RHNET agora

                driver.switch_to.window(driver.window_handles[0])
                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "principal"))
                click_on_invisible_element(driver, ((By.XPATH, '//div[text()="Pagamento Especial"]')))
                
                click(driver, (By.NAME, "browser1"))
                driver.switch_to.window(driver.window_handles[-1])
                click(driver, (By.XPATH, f'//input[@value="{codigo}"]'))
                click(driver, (By.XPATH, '//input[@value="OK"]'))
                driver.switch_to.window(driver.window_handles[0])
                switch_to_frame(driver, (By.NAME, "principal"))
                cpf = processo['cpf'].replace(".", "").replace("-", "")
                send_keys(driver, (By.XPATH, '//input[@name="CPF" and @type="text"]'), cpf, exception=False)
                time.sleep(1)

                click(driver, (By.XPATH, '//input[@value="Incluir"]'))
                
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
                
                
                click(driver, (By.XPATH, '//input[@name="browser1" and not(@disabled)]'))
                driver.switch_to.window(driver.window_handles[-1])
                click(driver, (By.XPATH, f'//input[@value="codg_58"]'))
                click(driver, (By.XPATH, '//input[@value="ok"]'))
                driver.switch_to.window(driver.window_handles[0])
                switch_to_frame(driver, (By.NAME, "principal"))
                
                data_atual = datetime.now()

                # Preenche os campos
                driver.find_element(By.NAME, "numDiplomaLegal").clear()
                driver.find_element(By.NAME, "numDiplomaLegal").send_keys(processo["processo"])

                driver.find_element(By.NAME, "historico").clear()
                driver.find_element(By.NAME, "historico").send_keys(processo["historico"])

                # Preenche a data (dia, mês e ano)
                driver.find_element(By.NAME, "diaDL").clear()
                driver.find_element(By.NAME, "diaDL").send_keys(data_atual.strftime("%d"))  # dd

                driver.find_element(By.NAME, "mesDL").clear()
                driver.find_element(By.NAME, "mesDL").send_keys(data_atual.strftime("%m"))  # mm

                driver.find_element(By.NAME, "anoDL").clear()
                driver.find_element(By.NAME, "anoDL").send_keys(data_atual.strftime("%Y"))  # yyyy

                # Clica no botão OK - versão mais robusta
                driver.find_element(By.XPATH, "//input[@value='OK']").click()
                
                if alert_is_present(driver):
                            alerta = driver.switch_to.alert
                            alerta.accept()
                
                
                        
                        
                                               
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}