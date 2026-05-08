import time
import logging
import re
from datetime import timedelta, datetime

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoAlertPresentException

from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, switch_to_frame, send_keys, clear
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.formatacoes_utils import formatar_cpf

def navegar_para_sfr(driver):
    realizar_login_expresso(driver)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="SFR"]'))).click()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dados do Servidor"]'))
    switch_to_frame(driver, (By.NAME, 'principal'))

def executar_acao_no_sistema(driver, dados: dict, acao: str) -> str:
    """
    acao pode ser: 'data_termino' (apenas preenche a data) ou 'inativar' (fluxo completo)
    """
    try:
        cpf_formatado = formatar_cpf(dados.get('cpf'))
        cpf_puro = dados.get('cpf')
        data_publicacao_raw = dados.get('data_publicacao') 
        
        try:
            data_obj = datetime.strptime(data_publicacao_raw, "%d/%m/%Y")
            data_subtraida = data_obj - timedelta(days=1)
            data_publicacao = data_subtraida.strftime("%d/%m/%Y")
        except:
            data_publicacao = data_publicacao_raw
        
        # 1. PESQUISAR
        clear(driver, (By.ID, 'formulario:campoCpfServidor'))
        send_keys(driver, (By.ID, 'formulario:campoCpfServidor'), cpf_formatado)
        click(driver, (By.ID, 'formulario:botaoPesquisarServidor'))

        nome_servidor = ""
        timeout = time.time() + 10 
        while not nome_servidor and time.time() < timeout:
            try:
                alert = driver.switch_to.alert
                alert.accept()
                return "erro"
            except NoAlertPresentException:
                pass
            try:
                nome_servidor = driver.find_element(By.NAME, "formulario:campoNomeServidor").get_attribute("value")
            except:
                pass
            time.sleep(0.5)

        if not nome_servidor: return "erro"

        # 2. VERIFICA SE JÁ ESTÁ INATIVO
        elemento_status = driver.find_element(By.NAME, 'formulario:j_id20')
        select_status = Select(elemento_status)
        
        if select_status.first_selected_option.text == "Inativo":
            driver.execute_script("arguments[0].click();", driver.find_element(By.ID, "formulario:botaoLimpar"))
            time.sleep(1)
            return "ja_cadastrado"

        # 3. VERIFICA CARGOS
        cargo = driver.find_element(By.XPATH, "//*[@id='formulario:tabelaServidorPessoa:tbody_element']/tr[1]/td[1]").text
        combo_cargos = Select(driver.find_element(By.ID, "formulario:comboCargos"))
        cargos_disponiveis = len(combo_cargos.options)

        try:
            linhas_unidade = driver.find_elements(By.XPATH, "//*[@id='formulario:tabelaServidorUnidade:tbody_element']/tr")
        except:
            linhas_unidade = []
        
        indice_linha_ativa = 0
        qtd_cargos_ativos = 0
        
        for i, linha in enumerate(linhas_unidade):
            textos_colunas = [col.text.strip() for col in linha.find_elements(By.TAG_NAME, "td")]
            datas_na_linha = sum(1 for texto in textos_colunas if re.match(r'^\d{2}/\d{2}/\d{4}$', texto))
            
            # Se tiver 1 data, está ativo. Se tiver 2 (e a ação for inativar), consideramos a última linha alterada
            if datas_na_linha == 1 or (datas_na_linha == 2 and acao == 'inativar'):
                qtd_cargos_ativos += 1
                indice_linha_ativa = i

        # If action is data_termino and no active rows (all data termino filled), return success
        if acao == 'data_termino' and qtd_cargos_ativos == 0:
            return "sucesso"

        force_inativacao = dados.get('forcar_inativacao', False)
        if isinstance(force_inativacao, str):
            force_inativacao = force_inativacao.lower() in ['true', '1', 'sim', 's']

        pode_prosseguir = False
        if (cargos_disponiveis == 1 and ("Vinculo/Cargo inativado no RHNet" in cargo or cargo == "")) or force_inativacao:
            pode_prosseguir = True
        elif qtd_cargos_ativos >= 1:
            pode_prosseguir = True

        if pode_prosseguir:
            
            # 4. DISPENSA (APENAS SE FOR INATIVAR)
            if acao == 'data_termino':
                try:
                    data_termino_dispensa = driver.find_element(By.XPATH, "//input[@title='Data do término da dispensa']").get_attribute("value")
                    if data_termino_dispensa == "Indefinido":
                        driver.switch_to.parent_frame()
                        driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, "//*[text()='Dispensa de Ponto']"))
                        WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it("principal"))
                        
                        clear(driver, (By.NAME, "formulario:cpf"))
                        send_keys(driver, (By.NAME, "formulario:cpf"), cpf_formatado)  # Use formatted CPF like VBA
                        click(driver, (By.XPATH, "//input[@value='Consultar']"))
                        
                        # Handle potential alert after consultar
                        try:
                            WebDriverWait(driver, 3).until(EC.alert_is_present())
                            driver.switch_to.alert.accept()
                            # If alert, skip the rest
                            raise Exception("Servidor não localizado na dispensa")
                        except TimeoutException:
                            pass
                        
                        # Click the edit icon (no wait, like VBA)
                        driver.find_element(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[5]/a/img").click()
                        send_keys(driver, (By.NAME, "formulario:dataTermino"), data_publicacao)
                        
                        # Handle alert like VBA: if present, accept; else scroll and click save, then accept
                        try:
                            WebDriverWait(driver, 3).until(EC.alert_is_present())
                            driver.switch_to.alert.accept()
                        except TimeoutException:
                            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                            click(driver, (By.NAME, "formulario:j_id25"))
                            try:
                                WebDriverWait(driver, 3).until(EC.alert_is_present())
                                driver.switch_to.alert.accept()
                            except TimeoutException:
                                pass

                        driver.switch_to.parent_frame()
                        driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, "//*[text()='Dados do Servidor']"))
                        WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it("principal"))
                        
                        clear(driver, (By.ID, 'formulario:campoCpfServidor'))
                        send_keys(driver, (By.ID, 'formulario:campoCpfServidor'), cpf_formatado)
                        click(driver, (By.ID, 'formulario:botaoPesquisarServidor'))
                        
                        while not driver.find_element(By.NAME, "formulario:campoNomeServidor").get_attribute("value"):
                            time.sleep(0.5)
                        time.sleep(1)
                except Exception as e:
                    logging.warning(f"Erro na dispensa para CPF {cpf_formatado}: {str(e)}")
                    # If error, return to SFR page
                    try:
                        driver.switch_to.parent_frame()
                        driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, "//*[text()='Dados do Servidor']"))
                        WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it("principal"))
                        
                        clear(driver, (By.ID, 'formulario:campoCpfServidor'))
                        send_keys(driver, (By.ID, 'formulario:campoCpfServidor'), cpf_formatado)
                        click(driver, (By.ID, 'formulario:botaoPesquisarServidor'))
                        
                        while not driver.find_element(By.NAME, "formulario:campoNomeServidor").get_attribute("value"):
                            time.sleep(0.5)
                        time.sleep(1)
                    except Exception as nav_e:
                        logging.error(f"Erro ao retornar para SFR após falha na dispensa: {str(nav_e)}")
                    # Continue without dispensa

            # =================================================================
            # 5. ALTERAR DADOS (Separado por Ação)
            # =================================================================
            
            # try:
            #     # Tenta pelo XPATH (Mais robusto)
            #     xpath_btn = f"//*[@id='formulario:tabelaServidorUnidade:tbody_element']/tr[{indice_linha_ativa + 1}]//img[@alt='Alterar']/parent::a"
            #     btn_alterar = driver.find_element(By.XPATH, xpath_btn)
            # except:
            #     # Fallback para o ID fixo
            #     id_botao_alterar = f"formulario:tabelaServidorUnidade:{indice_linha_ativa}:0:j_id76"
            #     btn_alterar = driver.find_element(By.ID, id_botao_alterar)
                
            # driver.execute_script("arguments[0].click();", btn_alterar)
            
            # Retry loop for clicking and waiting for load
            max_retries = 6
            for attempt in range(max_retries):
                try:
                    # Fallback para o ID fixo
                    btn_alterar = driver.find_element(By.NAME, "formulario:tabelaServidorUnidade:0:0:j_id76")
                    driver.execute_script("arguments[0].click();", btn_alterar)
                    time.sleep(1)

                    timeout = time.time() + 10
                    while not driver.find_element(By.ID, "formulario:dataInicioUnidade").get_attribute("value") and time.time() < timeout:
                        time.sleep(0.5)
                    
                    # Check if loaded
                    if driver.find_element(By.ID, "formulario:dataInicioUnidade").get_attribute("value"):
                        break  # Success
                    else:
                        if attempt < max_retries - 1:
                            time.sleep(2)  # Wait before retry
                        else:
                            raise Exception("Falha ao carregar lotação após tentativas")
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    time.sleep(2)  # Wait before retry
                
            # SE A AÇÃO FOR 'data_termino': Preenche a data e clica em adicionar
            if acao == 'data_termino':
                clear(driver, (By.NAME, "formulario:dataTerminoUnidade"))
                send_keys(driver, (By.NAME, "formulario:dataTerminoUnidade"), data_publicacao)
                click(driver, (By.NAME, "formulario:btnAdicionar"))
                
                timeout = time.time() + 10
                while driver.find_element(By.ID, "formulario:dataInicioUnidade").get_attribute("value") and time.time() < timeout:
                    time.sleep(0.5)
                    
            # SE A AÇÃO FOR 'inativar': Muda o status para 'I'
            elif acao == 'inativar':
                select_status = Select(driver.find_element(By.NAME, "formulario:j_id20"))
                select_status.select_by_value("I")
            
            time.sleep(1)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            btn_incluir = driver.find_element(By.ID, "formulario:botaoIncluir")
            driver.execute_script("arguments[0].click();", btn_incluir)
            time.sleep(1)
            
            # 6. TRATA ALERTA
            try:
                WebDriverWait(driver, 5).until(EC.alert_is_present())
                alert = driver.switch_to.alert
                mensagem_alerta = alert.text
                alert.accept()
                
                if "sucesso" not in mensagem_alerta.lower():
                    try: click(driver, (By.ID, "formulario:botaoLimpar"))
                    except: pass
                    return "erro"
                
                time.sleep(1)
                return "sucesso"
            except TimeoutException:
                try: click(driver, (By.ID, "formulario:botaoLimpar"))
                except: pass
                return "erro"
                
        else:
            try:
                driver.execute_script("arguments[0].click();", driver.find_element(By.ID, "formulario:botaoLimpar"))
                time.sleep(1)
            except: pass
            return "erro"

    except Exception as e:
        logging.error(f"Erro ao executar {acao} no CPF {dados.get('cpf')}: {str(e)}")
        try: click(driver, (By.ID, "formulario:botaoLimpar"))
        except: pass
        return "erro"

# 
# Serviços Principais
# 

def inativar_servidor_bot(cpf, data_publicacao, acao="inativar"):
    driver = iniciar_chrome()
    try:
        navegar_para_sfr(driver)
        dados = {"cpf": cpf, "data_publicacao": data_publicacao}
        return executar_acao_no_sistema(driver, dados, acao)
    finally:
        driver.quit()

def inativar_servidores_lote_bot(ocorrencias: list, acao="inativar"):
    driver = iniciar_chrome()
    resultados = []
    try:
        navegar_para_sfr(driver)
        for ocorrencia in ocorrencias:
            res = executar_acao_no_sistema(driver, ocorrencia, acao)
            resultados.append({
                "processo": ocorrencia.get("processo"),
                "sucesso": res == "sucesso",
                "ja_cadastrado": res == "ja_cadastrado"
            })
    finally:
        driver.quit()
        
    return resultados