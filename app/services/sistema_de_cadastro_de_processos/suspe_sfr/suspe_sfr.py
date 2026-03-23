# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import time
import logging
import re # IMPORTANTE: Necessário para a lógica de encontrar as datas
from datetime import timedelta, datetime

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoAlertPresentException

from app.utils.selenium_utils import (
    iniciar_chrome, 
    click, 
    click_on_invisible_element, 
    switch_to_frame, 
    send_keys, 
    clear,
    select_option
)
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Funções Auxiliares de Navegação
# =================================================================================================================================================================

def navegar_para_sfr(driver):
    """
    Realiza o login no Expresso e navega até a tela 'Dados do Servidor' no módulo SFR.
    """
    realizar_login_expresso(driver)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="SFR"]'))).click()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dados do Servidor"]'))
    switch_to_frame(driver, (By.NAME, 'principal'))

def executar_inativacao_no_sistema(driver, dados: dict) -> str:
    """
    Preenche o formulário de inativação para um servidor específico.
    Tradução fiel da função 'inativaServidor(rs)' do VBA, com inteligência para múltiplos cargos.
    """
    try:
        cpf_formatado = formatar_cpf(dados.get('cpf'))
        cpf_puro = dados.get('cpf')
        # 1. Get the raw date string (e.g., "01/04/2024")
        data_publicacao_raw = dados.get('data_publicacao') 
        
        # =====================================================================
        # NEW: SUBTRACT 1 DAY FROM DATA_PUBLICACAO
        # =====================================================================
        try:
            # Convert string to Python datetime object
            data_obj = datetime.strptime(data_publicacao_raw, "%d/%m/%Y")
            
            # Subtract exactly 1 day (Python handles months/years automatically!)
            data_subtraida = data_obj - timedelta(days=1)
            
            # Convert back to string format "DD/MM/YYYY"
            data_publicacao = data_subtraida.strftime("%d/%m/%Y")
            
            logging.info(f"Data original: {data_publicacao_raw} | Data -1 dia: {data_publicacao}")
        except Exception as e:
            logging.error(f"Erro ao converter a data {data_publicacao_raw}: {e}")
            # Fallback: if something goes wrong, use the original date
            data_publicacao = data_publicacao_raw
        
        # =====================================================================
        # 1. PESQUISAR O SERVIDOR
        # =====================================================================
        clear(driver, (By.ID, 'formulario:campoCpfServidor'))
        send_keys(driver, (By.ID, 'formulario:campoCpfServidor'), cpf_formatado)
        click(driver, (By.ID, 'formulario:botaoPesquisarServidor'))

        nome_servidor = ""
        timeout = time.time() + 10 
        while not nome_servidor and time.time() < timeout:
            try:
                alert = driver.switch_to.alert
                alert_text = alert.text
                alert.accept()
                logging.warning(f"Alerta ao pesquisar CPF {cpf_puro}: {alert_text}")
                return "erro"
            except NoAlertPresentException:
                pass
            
            try:
                nome_element = driver.find_element(By.NAME, "formulario:campoNomeServidor")
                nome_servidor = nome_element.get_attribute("value")
            except:
                pass
            time.sleep(0.5)

        if not nome_servidor:
            return "erro"

        # =====================================================================
        # 2. VERIFICA SE JÁ ESTÁ INATIVO
        # =====================================================================
        elemento_status = driver.find_element(By.NAME, 'formulario:j_id20')
        select_status = Select(elemento_status)
        
        if select_status.first_selected_option.text == "Inativo":
            logging.info(f"Servidor CPF {cpf_puro} já está Inativo no SFR.")
            driver.execute_script("arguments[0].click();", driver.find_element(By.ID, "formulario:botaoLimpar"))
            time.sleep(1)
            return "ja_cadastrado"

        # =====================================================================
        # 3. VERIFICA A SITUAÇÃO DO CARGO NO SFR (INTELIGÊNCIA DE MÚLTIPLOS CARGOS)
        # =====================================================================
        cargo = driver.find_element(By.XPATH, "//*[@id='formulario:tabelaServidorPessoa:tbody_element']/tr[1]/td[1]").text
        combo_cargos = Select(driver.find_element(By.ID, "formulario:comboCargos"))
        cargos_disponiveis = len(combo_cargos.options)

        try:
            linhas_unidade = driver.find_elements(By.XPATH, "//*[@id='formulario:tabelaServidorUnidade:tbody_element']/tr")
        except:
            linhas_unidade = []
        
        indice_linha_ativa = 0
        qtd_cargos_ativos = 0
        
        # Varre a tabela para encontrar qual linha está com a Data de Término em branco
        for i, linha in enumerate(linhas_unidade):
            colunas = linha.find_elements(By.TAG_NAME, "td")
            textos_colunas = [col.text.strip() for col in colunas]
            
            # Conta quantas datas (dd/mm/yyyy) existem na linha
            datas_na_linha = sum(1 for texto in textos_colunas if re.match(r'^\d{2}/\d{2}/\d{4}$', texto))
            
            # Se tem apenas 1 data (Data Início), a Data Término está em branco -> ATIVO
            if datas_na_linha == 1:
                qtd_cargos_ativos += 1
                indice_linha_ativa = i
            # Fallback: Se a penúltima coluna (Data Término) estiver vazia
            elif len(textos_colunas) >= 4 and textos_colunas[-2] == "":
                qtd_cargos_ativos += 1
                indice_linha_ativa = i

        pode_inativar = False
        
        # Regra 1: Apenas 1 cargo disponível e inativado no RHNet/Vazio
        if cargos_disponiveis == 1 and ("Vinculo/Cargo inativado no RHNet" in cargo or cargo == ""):
            pode_inativar = True
        # Regra 2: Múltiplos cargos, mas APENAS UM ativo (sem data de término)
        elif qtd_cargos_ativos == 1:
            pode_inativar = True

        if pode_inativar:
            
            # =================================================================
            # 4. VERIFICA SE POSSUI DISPENSA PARA REMOVER
            # =================================================================
            try:
                data_termino_dispensa = driver.find_element(By.XPATH, "//input[@title='Data do término da dispensa']").get_attribute("value")
                
                if data_termino_dispensa == "Indefinido":
                    driver.switch_to.parent_frame()
                    dispensa_btn = driver.find_element(By.XPATH, "//*[text()='Dispensa de Ponto']")
                    driver.execute_script("arguments[0].click();", dispensa_btn)
                    
                    WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it("principal"))
                    
                    clear(driver, (By.NAME, "formulario:cpf"))
                    send_keys(driver, (By.NAME, "formulario:cpf"), cpf_puro)
                    click(driver, (By.XPATH, "//input[@value='Consultar']"))
                    
                    img_link = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[5]/a/img")))
                    img_link.click()
                    
                    send_keys(driver, (By.NAME, "formulario:dataTermino"), data_publicacao)
                    
                    try:
                        alert = driver.switch_to.alert
                        alert.accept()
                    except NoAlertPresentException:
                        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                        click(driver, (By.NAME, "formulario:j_id25"))
                        try:
                            WebDriverWait(driver, 3).until(EC.alert_is_present())
                            driver.switch_to.alert.accept()
                        except TimeoutException:
                            pass

                    driver.switch_to.parent_frame()
                    sfr_btn = driver.find_element(By.XPATH, "//*[text()='Dados do Servidor']")
                    driver.execute_script("arguments[0].click();", sfr_btn)
                    
                    WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it("principal"))
                    
                    clear(driver, (By.ID, 'formulario:campoCpfServidor'))
                    send_keys(driver, (By.ID, 'formulario:campoCpfServidor'), cpf_formatado)
                    click(driver, (By.ID, 'formulario:botaoPesquisarServidor'))
                    
                    while not driver.find_element(By.NAME, "formulario:campoNomeServidor").get_attribute("value"):
                        time.sleep(0.5)
                    time.sleep(1)
            except Exception as e:
                logging.warning(f"Erro ao tratar dispensa de ponto: {e}")

            # =================================================================
            # 5. SELECIONA A SITUAÇÃO DO CARGO E INATIVA
            # =================================================================
            try:
                # Tenta pelo XPATH (Mais robusto, clica na imagem de alterar da linha correta)
                xpath_btn = f"//*[@id='formulario:tabelaServidorUnidade:tbody_element']/tr[{indice_linha_ativa + 1}]//img[@alt='Alterar']/parent::a"
                btn_alterar = driver.find_element(By.XPATH, xpath_btn)
            except:
                # Fallback para o ID fixo
                id_botao_alterar = f"formulario:tabelaServidorUnidade:{indice_linha_ativa}:0:j_id76"
                btn_alterar = driver.find_element(By.ID, id_botao_alterar)
                
            driver.execute_script("arguments[0].click();", btn_alterar)
            
            timeout = time.time() + 10
            while not driver.find_element(By.ID, "formulario:dataInicioUnidade").get_attribute("value") and time.time() < timeout:
                time.sleep(0.5)
                
            clear(driver, (By.NAME, "formulario:dataTerminoUnidade"))
            send_keys(driver, (By.NAME, "formulario:dataTerminoUnidade"), data_publicacao)
            click(driver, (By.NAME, "formulario:btnAdicionar"))
            
            timeout = time.time() + 10
            while driver.find_element(By.ID, "formulario:dataInicioUnidade").get_attribute("value") and time.time() < timeout:
                time.sleep(0.5)
                
            select_status = Select(driver.find_element(By.NAME, "formulario:j_id20"))
            select_status.select_by_value("I")
            time.sleep(1)
            
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            btn_incluir = driver.find_element(By.ID, "formulario:botaoIncluir")
            driver.execute_script("arguments[0].click();", btn_incluir)
            time.sleep(1)
            
            # =================================================================
            # 6. TRATA O ALERTA FINAL DE SUCESSO/ERRO
            # =================================================================
            try:
                WebDriverWait(driver, 5).until(EC.alert_is_present())
                alert = driver.switch_to.alert
                mensagem_alerta = alert.text
                alert.accept()
                
                if "sucesso" not in mensagem_alerta.lower():
                    try:
                        click(driver, (By.ID, "formulario:botaoLimpar"))
                    except:
                        pass
                    return "erro"
                
                time.sleep(1)
                return "sucesso"
            except TimeoutException:
                try:
                    click(driver, (By.ID, "formulario:botaoLimpar"))
                except:
                    pass
                return "erro"
                
        else:
            # =================================================================
            # 7. ERRO: CARGO ATIVO OU MÚLTIPLOS ATIVOS
            # =================================================================
            logging.warning(f"Cargo ativo ou múltiplos cargos ativos para o CPF {cpf_puro}")
            try:
                # Clica em limpar para resetar a tela para o próximo CPF do lote
                driver.execute_script("arguments[0].click();", driver.find_element(By.ID, "formulario:botaoLimpar"))
                time.sleep(1)
            except:
                pass
            return "erro"

    except Exception as e:
        logging.error(f"Erro ao inativar CPF {dados.get('cpf')}: {str(e)}")
        try:
            click(driver, (By.ID, "formulario:botaoLimpar"))
        except:
            pass
        return "erro"

# =================================================================================================================================================================
# Serviços Principais (Chamados pelas Rotas)
# =================================================================================================================================================================

def inativar_servidor_bot(cpf, data_publicacao):
    """ Serviço 1: Execução ÚNICA """
    driver = iniciar_chrome()
    try:
        navegar_para_sfr(driver)
        dados = {"cpf": cpf, "data_publicacao": data_publicacao}
        return executar_inativacao_no_sistema(driver, dados)
    except Exception as e:
        logging.error(f"Erro fatal na automação única do SUSPE: {str(e)}")
        return "erro"
    finally:
        driver.quit()

def inativar_servidores_lote_bot(ocorrencias: list):
    """ Serviço 2: Execução em LOTE """
    driver = iniciar_chrome()
    resultados = []
    try:
        navegar_para_sfr(driver)
        for ocorrencia in ocorrencias:
            res = executar_inativacao_no_sistema(driver, ocorrencia)
            resultados.append({
                "processo": ocorrencia.get("processo"),
                "sucesso": res == "sucesso",
                "ja_cadastrado": res == "ja_cadastrado"
            })
    except Exception as e:
        logging.error(f"Erro fatal na automação em lote do SUSPE: {str(e)}")
    finally:
        driver.quit()
        
    return resultados