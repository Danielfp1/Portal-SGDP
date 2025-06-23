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

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import create_context
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_firefox, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_UNIDADES
from app.utils.multiprocessing_utils import criar_processos, criar_threads

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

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
            
            # trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Clicar no botão de Incluir Formação Escolar            
            driver.find_element(By.NAME, "incluir").click()
            
            #Clicar no botão (...) do curso
            driver.find_element(By.NAME, "browserCurso").click()
            
            # trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            #Clicar no botão(...) Tipos de Curso
            driver.find_element(By.NAME, "browser1").click()
            
            cursos = []
            tipo_cursos = [ "Graduação", "Especialização", "Mestrado", "Doutorado", "Pós - Doutorado", "Mestrado Profissionalizante",]
            
            for i in range(1,19):
            
                # trocar para a janela que acabou de abrir
                driver.switch_to.window(driver.window_handles[-1])
                        
                # Seleciona o tipo de curso
                driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody/tr[" + str(i) + "]/td[1]/input").click()
            
            
                #Clicar no botão (OK)
                driver.find_element(By.CLASS_NAME, "botao").click()
                
                # Volta para a janela anterior
                driver.switch_to.window(driver.window_handles[-1])	
                
                #Clicar no pesquisar
                driver.find_element(By.NAME, "pesquisar").click()
            
                # Obtendo a tabela de cursos
                tabela = driver.find_element(By.XPATH, "/html/body/form/center[2]/div/div/div[2]/div/div[2]/table")
                 
                # Percorrendo as linhas da tabela
                for linha in tabela.find_elements(By.TAG_NAME, "tr"):
                    
                    #Dando o nome da variavel(colunas), buscandodentro de linha as colunas e guardando dentro da variavel
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                    
                    if len(colunas) == 0:
                        continue 
                    
                    # adicionado dentro de lista o dicionario com os dados do curso
                    cursos.append(
                        {
                            "Código": colunas[1].text,
                            "Descrição": colunas[2].text,
                            "Status": colunas[3].text,
                            "Tipo": tipo_cursos[i-1]
                        }
                    )    
                
                if i <18: 
                    
                    driver.find_element(By.NAME, "browser1").click() 
                    
            print("finish")
        