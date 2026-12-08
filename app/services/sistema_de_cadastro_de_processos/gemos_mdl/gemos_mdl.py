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
from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def ocorrencia_modulacoes(processo, cpf, vinculo, tipo_aposentadoria, data_publicacao, portaria):
    """
    Baixa as modulações dos vínculos fornecidos.
    """

    # Inicia o driver
    driver = iniciar_chrome()

    # O try/finally fecha o Chrome mesmo quando a automação falha
    try:
        realizar_login_mdl(driver)

        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()

        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Cadastro de Ocorrências"]'))).click()

        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'cphFuncionalidade_btnNovo'))).click()

        # Preenche o CPF
        # cphFuncionalidade_cphCampos_txtServidor_TxtCodigo
        time.sleep(0.5)
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo'))).clear()
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo'))).send_keys(cpf)
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()  # Remove o foco do campo de CPF para consultar 
        time.sleep(0.5)
        try:
            # Try to find the multiselect dropdown button
            btn_vinculo = driver.find_element(By.XPATH, "//button[contains(@class, 'multiselect') and contains(@class, 'dropdown-toggle')]")
        
            # If the button says "Selecione", it means there are multiple options and none is selected
            if "Selecione" in btn_vinculo.text:
                btn_vinculo.click() # Open the dropdown
                time.sleep(0.5) # Wait for the dropdown animation
            
                # Find the option that contains the specific 'vinculo' value.
                # Bootstrap multiselect creates a <ul> with labels for each option.
                opcao_vinculo = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, f"//ul[contains(@class, 'multiselect-container')]//label[contains(., '{vinculo}')]"))
                )
                opcao_vinculo.click() # Click the correct vinculo
            
                # Click the button again to close the dropdown menu
                btn_vinculo.click()
                time.sleep(0.5)
            
        except Exception as e:
            # If the button is not found or throws an error, it means the user only has 1 vinculo 
            # and the system auto-selected it. We just pass and continue the execution.
            pass
        # =====================================================================

        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$txtDataInicial$ctl00'))).click()
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$txtDataInicial$ctl00'))).send_keys(data_publicacao)

            # name = "ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia"
            # onchange = "javascript:setTimeout('__doPostBack(\'ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia\',\'\')', 0)""

        # Registrar tipo aposentadoria

        mapa_ocorrencia = {
            "Voluntária": "10",
            "Judicial": "12",
            "Compulsória": "11",
            "Invalidez": "9",
            "Incapacidade": "25"
        }
    
        valor_select = mapa_ocorrencia.get(tipo_aposentadoria)

        if not valor_select:
            raise ValueError(f"Tipo de aposentadoria não mapeado ou inválido: {tipo_aposentadoria}")

        # 3. Encontra o elemento Select na tela
        ddl_ocorrencia = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia'))
        )

        # 4. Usa a classe Select do Selenium para escolher a opção pelo Value
        select = Select(ddl_ocorrencia)
        select.select_by_value(valor_select)

        # 5. IMPORTANTE: Como o select tem um __doPostBack no onchange, 
        # a página vai dar um refresh parcial. Aguardamos 1 segundo para estabilizar.
        time.sleep(1)

        # Final inserir N°/Ano Portaria:
        ano_publicacao = data_publicacao.split('/')[-1]

        value_ano_portaria = f"{portaria}/{ano_publicacao} - {processo}"
        campo_portaria = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtNumeroPortaria'))
        )
        campo_portaria.clear()
        campo_portaria.send_keys(value_ano_portaria)

        time.sleep(0.5)

        campo_incluir = WebDriverWait(driver,10).until(
            EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_btnIncluir'))
        )
        campo_incluir.click()

        time.sleep(0.5)

        painel_mensagem = driver.find_element(By.ID, 'painelMensagem')

        # Lê a mensagem do MDL só se o painel estiver visível (display: block)
        texto_mensagem = ""
        if painel_mensagem.is_displayed():
            texto_mensagem = painel_mensagem.text.lower()

        # Verifica se é a mensagem de que já existe uma ocorrência ativa
        if "não pode ser efetuada" in texto_mensagem or "outra ocorrência ativa" in texto_mensagem:
            print(f"Aviso: Ocorrência já existia no MDL para o processo {processo}.")
            # Tratamos como SUCESSO, pois a ocorrência já está lá!
            return "ja_cadastrado"

        elif "operação realizada com sucesso" in texto_mensagem:
            print(f"Aviso: Ocorrência inserida no MDL para o processo {processo}.")
            return "sucesso"

        else:
            # Qualquer outra mensagem (ou nenhuma) é tratada como falha
            return False

    finally:
        driver.quit()


def ocorrencia_modulacoes_lote(lista_ocorrencias):
    """
    Executa a inserção de ocorrências em lote, abrindo o navegador apenas uma vez.
    """
    resultados = []
    
    if not lista_ocorrencias:
        return resultados

    # Inicia o driver UMA ÚNICA VEZ
    driver = iniciar_chrome()
    
    try:
        realizar_login_mdl(driver)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Cadastro de Ocorrências"]'))).click()
        # Clica no menu para garantir que estamos na tela certa a cada iteração
        time.sleep(0.5)

        # Loop passando por cada processo da lista
        for item in lista_ocorrencias:
            processo = item.get('processo')
            cpf = item.get('cpf')
            vinculo = item.get('vinculo')
            tipo_aposentadoria = item.get('tipo_aposentadoria')
            data_publicacao = item.get('data_publicacao')
            portaria = item.get('portaria')

            # if tipo_aposentadoria == 'Incapacidade':
            #     print(f"Erro processo com tipo_aposentadoria: {tipo_aposentadoria}")
            #     resultados.append({"processo": processo, "sucesso": False})
            #     continue
            
            try:
                # cpf_ocorrencia = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo')))
                # cpf_ocorrencia.clear()
                # cpf_ocorrencia.send_keys(cpf)
                # WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()
                # time.sleep(0.5)
                
                # # 1. Clica no botão "Listar"
                # btn_listar = WebDriverWait(driver, 5).until(
                #     EC.element_to_be_clickable((By.XPATH, "//*[contains(@value, 'Listar') or contains(text(), 'Listar')]"))
                # )
                # btn_listar.click()
                # time.sleep(0.5) # Aguarda a tabela carregar

                # painel_mensagem = driver.find_element(By.ID, 'painelMensagem')
                # # Verifica se ele está visível (display: block)
                # if painel_mensagem.is_displayed():
                #     texto_mensagem = painel_mensagem.text.lower()

                #     if "nenhum registro encontrado" in texto_mensagem:
                #         btn_fechar = painel_mensagem.find_element(By.XPATH, ".//*[contains(text(), 'Fechar') or @value='Fechar']")
                #         btn_fechar.click()

                # # 2. Verifica se a tabela de listagem apareceu e tem registros (linhas)
                # botao_tabela = driver.find_elements(By.ID, "cphFuncionalidade_gdvListagem_ImageButton1_0")
                
                # if len(botao_tabela) > 0:
                #     print(f"Ocorrência existente encontrada para o processo {processo}. Iniciando exclusão...")
                    
                #     # Tratamos como SUCESSO, pois a ocorrência já está lá!
                #     resultados.append({"processo": processo, "ja_enviado": True})
                #     btn_fechar = painel_mensagem.find_element(By.XPATH, ".//*[contains(text(), 'Fechar') or @value='Fechar']")
                #     btn_fechar.click()
                #     time.sleep(0.5) # Waits half a second for the animation to close
                #     WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
                #     WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Cadastro de Ocorrências"]'))).click()
                #     # Clica no menu para garantir que estamos na tela certa a cada iteração
                #     time.sleep(0.5)
                #     continue # Pula para o próximo processo do loop

                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'cphFuncionalidade_btnNovo'))).click()
                # Preenche o CPF
                time.sleep(0.5)
                campo_cpf = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo')))
                campo_cpf.clear()
                campo_cpf.send_keys(cpf)
                WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()
                time.sleep(0.5)
                
                # Lógica de Vínculos Múltiplos
                try:
                    btn_vinculo = driver.find_element(By.XPATH, "//button[contains(@class, 'multiselect') and contains(@class, 'dropdown-toggle')]")
                    if "Selecione" in btn_vinculo.text:
                        btn_vinculo.click()
                        time.sleep(0.5)
                        opcao_vinculo = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, f"//ul[contains(@class, 'multiselect-container')]//label[contains(., '{vinculo}')]"))
                        )
                        opcao_vinculo.click()
                        btn_vinculo.click()
                        time.sleep(0.5)
                except Exception:
                    pass

                # Data Inicial
                campo_data = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$txtDataInicial$ctl00')))
                campo_data.clear()
                campo_data.send_keys(data_publicacao)

                # Tipo aposentadoria
                mapa_ocorrencia = {
                    "Voluntária": "10", "Judicial": "12", "Compulsória": "11",
                    "Invalidez": "9", "Incapacidade": "25"
                }
                valor_select = mapa_ocorrencia.get(tipo_aposentadoria)
                if not valor_select:
                    raise ValueError(f"Tipo inválido: {tipo_aposentadoria}")

                ddl_ocorrencia = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia')))
                select = Select(ddl_ocorrencia)
                select.select_by_value(valor_select)
                time.sleep(1)

                # Portaria
                ano_publicacao = data_publicacao.split('/')[-1]
                value_ano_portaria = f"{portaria}/{ano_publicacao} - {processo}"
                campo_portaria = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtNumeroPortaria')))
                campo_portaria.clear()
                campo_portaria.send_keys(value_ano_portaria)
                time.sleep(0.5)

                # Incluir
                campo_incluir = WebDriverWait(driver,10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_btnIncluir')))
                campo_incluir.click()
                # Wait a moment for the system to process and potentially show the message
                time.sleep(1.5)

                # =====================================================================
                # VERIFICAÇÃO DO PAINEL DE MENSAGEM (OCORRÊNCIA JÁ EXISTENTE)
                # =====================================================================
                try:
                    # Tenta encontrar o painel de mensagem na tela
                    painel_mensagem = driver.find_element(By.ID, 'painelMensagem')
                    
                    # Verifica se ele está visível (display: block)
                    if painel_mensagem.is_displayed():
                        texto_mensagem = painel_mensagem.text.lower()
                        
                        # Verifica se é a mensagem de que já existe uma ocorrência ativa
                        if "não pode ser efetuada" in texto_mensagem or "outra ocorrência ativa" in texto_mensagem:
                            print(f"Aviso: Ocorrência já existia no MDL para o processo {processo}.")
                            # Tratamos como SUCESSO, pois a ocorrência já está lá!
                            resultados.append({"processo": processo, "ja_cadastrado": True})
                            btn_fechar = painel_mensagem.find_element(By.XPATH, ".//*[contains(text(), 'Fechar') or @value='Fechar']")
                            btn_fechar.click()
                            time.sleep(0.5) # Waits half a second for the animation to close
                            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
                            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Cadastro de Ocorrências"]'))).click()
                            # Clica no menu para garantir que estamos na tela certa a cada iteração
                            time.sleep(0.5)
                            continue # Pula para o próximo processo do loop
                        
                        elif "operação realizada com sucesso" in texto_mensagem:
                            print(f"Aviso: Ocorrência inserida no MDL para o processo {processo}.")
                            # Tratamos como SUCESSO, pois a ocorrência foi inserida!
                            resultados.append({"processo": processo, "sucesso": True})
                            btn_fechar = painel_mensagem.find_element(By.XPATH, ".//*[contains(text(), 'Fechar') or @value='Fechar']")
                            btn_fechar.click()
                            time.sleep(0.5) # Waits half a second for the animation to close

                            continue # Pula para o próximo processo do loop

                        else:
                            # Se for outro tipo de erro (ex: erro de sistema), tratamos como falha
                            print(f"Erro retornado pelo MDL para {processo}: {painel_mensagem.text}")
                            resultados.append({"processo": processo, "sucesso": False})
                            continue # Pula para o próximo processo do loop

                except Exception:
                    # Sem o painel de mensagem na tela não há confirmação do MDL
                    pass

                # Sem a mensagem de sucesso, conta como falha: se a ocorrência entrou, o reenvio cai em "já cadastrado"
                print(f"Sem confirmação do MDL para o processo {processo}.")
                resultados.append({"processo": processo, "sucesso": False})
                
            except Exception as e:
                print(f"Erro no processo {processo}: {e}")
                # Anota que falhou, mas o loop continua para o próximo processo
                resultados.append({"processo": processo, "sucesso": False})

    except Exception as e:
        print(f"Erro fatal no lote: {e}")
    finally:
        # Fecha o navegador no final do lote
        try:
            driver.quit()
        except:
            pass
            
    return resultados