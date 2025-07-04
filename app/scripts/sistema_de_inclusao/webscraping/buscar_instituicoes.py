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
from app.utils.selenium_utils import iniciar_firefox, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials
from app.utils.pandas_utils import exportar_para_excel
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_INSITUICOES_ENSINO
from app.scripts.sistema_de_inclusao.updates.instituicoes import atualizar_instituicoes


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def buscar_dados_tabela(driver, uf, pais, instituicoes):
    # Obtendo tabela
    tabela = get_table_data(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"))
    
    # Percorre a tabela de instituições
    for linha in tabela:
        if linha:
            # Adciona a lista a instituição
            instituicoes.append(
                {
                    "id" : linha[1],
                    "nome" : linha[2],
                    "pais" : pais,
                    "uf" : uf
                }
            )

def buscar_instituicoes_rhnet():
    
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
            send_keys(driver, (By.NAME, "CPF"), "063.431.611-71")
            
            # Clica no botão de pesquisa
            click(driver, (By.NAME, "pesquisar"))
            
            # Seleciona o servidor
            click(driver, (By.NAME, "selRegistro"))
            
            # Clica no botão de Alterar
            click(driver, (By.NAME, "Alterar"))
            
            # Clica no botão Manter Formação Escolar
            click(driver, (By.XPATH, "/html/body/center[2]/form/table[8]/tbody/tr[1]/td[2]/a"))
            
            # Trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Clicar no botão de Incluir Formação Escolar            
            click(driver, (By.NAME, "incluir"))
            
            # Clicar no botão (...) do curso
            click(driver, (By.NAME, "browserInstituicao"))
            
            # Trocar para a janela que acabou de abrir
            driver.switch_to.window(driver.window_handles[-1])
            
            # Busca o elemento de paises
            select_pais = driver.find_element(By.NAME, "PAIS")

            # Conta a quantidade de países
            quantidade_paises= len(select_pais.find_elements(By.TAG_NAME, "option"))
            
            # Cria a lista de instituições
            instituicoes = []
            
            # Percorre a quantidade de paises
            for i in range(1, quantidade_paises + 1):
                sleep(1)

                # Seleciona o elemento (país)
                click(driver, (By.XPATH,"/html/body/form/center[1]/table/tbody/tr[1]/td[2]/select/option[" + str(i) + "]"))
                
                # Clica em consultar
                click(driver, (By.CLASS_NAME, "botao"))

                if alert_is_present(driver):
                    # Clica em aceitar o alerta que aparecer
                    alert = Alert(driver)
                    alert.accept()
                
                sleep(1)
                
                # Busca o select onde está os países
                select_pais = driver.find_element(By.NAME, "PAIS")
                
                # Cria um objeto Select
                selection_pais = Select(select_pais) 
                
                # Busca o pais selecionado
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
                        click(driver, (By.CLASS_NAME, "botao"))
                        
                        if alert_is_present(driver):
                            # Clica em aceitar o alerta que aparecer
                            alert = Alert(driver)
                            alert.accept()
                        
                        sleep(1)
                        
                        # Verifica se tem registros na tabela
                        if driver.find_elements(By.CLASS_NAME, "dataTables_empty"):
                            continue
                        
                        # Salva os dados da tabela
                        buscar_dados_tabela(driver, uf, pais, instituicoes)
                else:
                    # Define o UF como hifen
                    uf = "-"
                    
                    # Verifica se tem registros na tabela
                    if driver.find_elements(By.CLASS_NAME, "dataTables_empty"):
                        continue

                    # Salva os dados da tabela
                    buscar_dados_tabela(driver, uf, pais, instituicoes)
            
            exportar_para_excel(instituicoes, PATH_INSITUICOES_ENSINO)
            return {"status": "success", "message": "Instituições buscadas com sucesso!"}
    
    except Exception as e:
        return {"status": "error", "message": "Erro ao buscar as instituições no rhnet", "traceback": e}

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        
        # Executa o webscraping das instituições no rhnet
        response = buscar_instituicoes_rhnet()

        if response["status"] == "success":
            atualizar_instituicoes()
        else:
            print(f"{response["message"]} - Traceback: {response["traceback"]}" )