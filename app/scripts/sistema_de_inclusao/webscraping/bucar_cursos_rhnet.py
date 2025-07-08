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
from selenium.webdriver.common.alert import Alert
from selenium.common import exceptions

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import create_context
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_firefox, click, send_keys, click_on_invisible_element, alert_is_present
from app.utils.expresso_utils import realizar_login_with_credentials
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CURSOS
from app.scripts.sistema_de_inclusao.updates.cursos import atualizar_cursos

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def buscar_cursos_rhnet():
    try:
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
            send_keys(driver, (By.NAME, "CPF"), ("063.431.611-71"))
            
            # Clica no botão de pesquisa
            click(driver, (By.NAME, "pesquisar"))
            
            # Seleciona o servidor
            click(driver, (By.NAME, "selRegistro"))
            
            # Clica no botão de Alterar
            click(driver, (By.NAME, "Alterar"))
            
            # Clica no botão Manter Formação Escolar
            click(driver, (By.XPATH, "/html/body/center[2]/form/table[8]/tbody/tr[1]/td[2]/a"))
            
            # trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Clicar no botão de Incluir Formação Escolar            
            click(driver, (By.NAME, "incluir"))
            
            #Clicar no botão (...) do curso
            click(driver, (By.NAME, "browserCurso"))
            
            # trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            #Clicar no botão(...) Tipos de Curso
            click(driver, (By.NAME, "browser1"))
            
            cursos = []
            
            for i in range(1,19):
            
                # trocar para a janela que acabou de abrir
                driver.switch_to.window(driver.window_handles[-1])
                        
                # Seleciona o tipo de curso
                click(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody/tr[" + str(i) + "]/td[1]/input"))
            
                #Clicar no botão (OK)
                click(driver, (By.CLASS_NAME, "botao"))
                
                # Volta para a janela anterior
                driver.switch_to.window(driver.window_handles[-1])	
                
                tipo_curso = driver.find_element(By.NAME, "descTipoCurso").get_attribute("value")

                #Clicar no pesquisar
                click(driver, (By.NAME, "pesquisar"))
                
                if alert_is_present(driver):
                        alert = Alert(driver)
                        alert.accept()
                        click(driver, (By.NAME, "browser1"))
                        continue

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
                            "id": colunas[1].text,
                            "descricao": colunas[2].text,
                            "status": colunas[3].text,
                            "tipo_curso": tipo_curso
                        }
                    )    
                
                if i <18: 

                    click(driver, (By.NAME, "browser1"))

                    if alert_is_present(driver):
                        alert = Alert(driver)
                        alert.accept()

        logging.info("Salvando planilha dados buscados no webscrapping")
        exportar_para_excel(cursos, PATH_CURSOS)
        return {"status": "success", "message": "Cursos buscados com sucesso!"}
    
    except Exception as e:
        return {"status": "error", "message": "Erro ao buscar as instituições no rhnet", "traceback": e}

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        response = buscar_cursos_rhnet()
        
        if response['status'] == "success":
            atualizar_cursos()
        else:
            print(f"{response["message"]} - Traceback: {response["traceback"]}" )