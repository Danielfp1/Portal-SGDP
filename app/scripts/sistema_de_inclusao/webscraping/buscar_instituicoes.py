# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import datetime
import sys

# Imports de terceiros
from flask import session
from selenium.webdriver.common.by import By
from selenium.common import exceptions

# Importa da biblioteca a class Select
from selenium.webdriver.support.ui import Select

#Alerta selenium
from selenium.webdriver.common.alert import Alert

#from app.utils.pandas_utils import exportar_para_excel
#from app.utils.pandas_utils import exportar_para_excel

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports locais
from time import sleep
from app.config.config import create_context
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_firefox, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_UNIDADES
from app.utils.multiprocessing_utils import criar_processos, criar_threads

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def buscar_dados_tabela(driver, uf, pais, instituicoes):
    # Verifica se tem registros na tabela
    if driver.find_elements(By.CLASS_NAME, "dataTables_empty"):
        return
    
    # Obtendo tabela
    tabela = driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table")
    
    # Percorre a tabela de instituições
    for linha in tabela.find_elements(By.TAG_NAME, "tr" ):
        
        # Busca as colunas
        colunas = linha.find_elements(By.TAG_NAME, "td")
        
        # Verifica se tem colunas
        if len(colunas) == 0:
            continue
        
        # Adciona a lista a instituição
        instituicoes.append(
            {
                "Código" : colunas[1].text,
                "Descrição" : colunas[2].text,
                "País" : pais,
                "UF" : uf
            }
        )

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():


        # Iniciando o driver
        with iniciar_firefox(headless=False) as driver:

            # Realiza login no Expresso
            realizar_login_with_credentials(driver, '06343161171', '1072697ass')  
            
            # Acessa o RHNet
            click(driver, (By.XPATH, '//*[text()="RHNet"]'))
            
            # Entra no frame principal
            driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
                        
            # Clica em Unidades Administrativa 
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Servidor / Pensionista Previdenciário"]'))
            
            # Digita o CPF
            driver.find_element(By.NAME, "CPF").send_keys("06343161171")
            
            # Clica no botão de pesquisa
            driver.find_element(By.NAME, "pesquisar").click()
            
            # Seleciona o servidor
            driver.find_element(By.NAME, "selRegistro").click()
            
            # Clica no botão de Alterar
            driver.find_element(By.NAME, "Alterar").click()
            
            # Clica no botão Manter Formação Escolar
            driver.find_element(By.XPATH, "/html/body/center[2]/form/table[8]/tbody/tr[1]/td[2]/a").click()
            
            # Trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Clicar no botão de Incluir Formação Escolar            
            driver.find_element(By.NAME, "incluir").click()
            
            #Clicar no botão (...) do curso
            driver.find_element(By.NAME, "browserInstituicao").click()
            
             # Trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Busca o select onde está os países
            select = driver.find_element(By.NAME, "PAIS")
            
            # Conta a quantidade de países
            quantidade_paises= len(driver.find_elements(By.TAG_NAME, "option"))
            
            # Cria a lista de instituições
            instituicoes = []
            
            # Percorre a quantidade de paises
            for i in range(1, quantidade_paises):
                sleep(2)
                
                # Seleciona o elemento (país)
                driver.find_element(By.XPATH,"/html/body/form/center[1]/table/tbody/tr[1]/td[2]/select/option[" + str(i) + "]").click()
                
                # Clica em consultar
                driver.find_element(By.CLASS_NAME, "botao").click()

                # Clica em aceitar o alerta que aparecer
                alert = Alert(driver)
                alert.accept()
                
                sleep(1)
                
                # Busca o select onde está os países
                select_pais = driver.find_element(By.NAME, "PAIS")
                
                # Cria um objeto Select
                selection_pais = Select(select_pais) 
                
                pais = selection_pais.first_selected_option.text
                
                if pais == "BRASIL":
                   
                    # Pega o elemento
                    select_uf = driver.find_element(By.NAME, "UF")
                    
                    # Cria um objeto select_uf 
                    selection_uf = Select(select_uf)
                    
                    # Percorrer a tabela de UF e salvar as instituições na lista
                    for i in range(1, len(selection_uf.options)): 
                        
                         # Pega o elemento
                        select_uf = driver.find_element(By.NAME, "UF")
                    
                        # Cria um objeto select_uf 
                        selection_uf = Select(select_uf)  
                       
                        # Seleciona a UF pelo índice
                        selection_uf.select_by_index(i)
                        
                        # Pegando o texto da caixa select (UF) 
                        uf = selection_uf.first_selected_option.text 
                         
                         # Clica em consultar
                        driver.find_element(By.CLASS_NAME, "botao").click()
                        
                        # Clica em aceitar o alerta que aparecer
                        alert = Alert(driver)
                        alert.accept()
                        sleep(1)
                        
                        # Salva os dados da tabela
                        buscar_dados_tabela(driver, uf, pais, instituicoes)
                else:
                    # Define o UF como hifen
                    uf = "-"
                    
                    # Salva os dados da tabela
                    buscar_dados_tabela(driver, uf, pais, instituicoes)
        print (instituicoes)        