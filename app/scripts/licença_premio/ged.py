# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================
# Imports padrões
import sys
import os
import shutil
import pyodbc
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports de terceiros
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from time import sleep

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, wait_for_staleness_or_timeout, send_keys

################################################################################################################################################################################################
# Funções
################################################################################################################################################################################################

def conectar_access():
    """Conecta ao MS Access"""
    try:
        conn_string = (
            f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
            f"DBQ={r"Z:\SUPGDP\SISTEMA_SGDP\Roberta\Server\CÁLCULO LICENÇA PRÊMIO_server.accdb"};"
        )
        
        conn_access = pyodbc.connect(conn_string)
        print("Conectado ao MS Access com sucesso!")
        return conn_access
        
    except Exception as e:
        print(f"Erro ao conectar MS Access: {e}")
        return False

def buscar_dossies():
    """
    Busca dossiês no GED
    """
    pasta_destino = "Z:\SUPGDP\SISTEMA_SGDP\DossieGED"
    pasta_download = r"C:\Users\06343161171\Downloads"
    try:
        # Faz a conexão com o access
        conn_access = conectar_access()
        cursor = conn_access.cursor()

        # Inicia a instânica do driver
        with iniciar_chrome(download_path=pasta_download) as driver:
            # Inicia o objeto
            actions = ActionChains(driver)

            # Acessa a página de login
            driver.get("https://ged.educacao.go.gov.br/seduc-go/index.jsp")

            # Insere as credenciais e faz o login
            send_keys(driver, (By.ID, "login"), "hudson.oliveira")
            click(driver, (By.XPATH, "//*[@id='senhaLabel']"))
            actions.send_keys("Dy3036910").send_keys(Keys.ENTER)
            actions.perform()

            # Clica em consultar documento
            click(driver, (By.CLASS_NAME, "btn-consulta-documento"))
            
            # Faz a consulta dos CPFs que precisam dos dossies baixados
            df_cpfs = pd.read_sql("SELECT CPF FROM LICENCA_PREMIO WHERE (HISTORICO = '1 'OR HISTORICO = '2') AND id_vinculo = 0 GROUP BY CPF", conn_access)

            # Percorre os CPFs
            for index, registro in df_cpfs.iterrows():
                cpf = str(registro.get("CPF"))
                
                # Retira os pontos e hifen
                cpf = cpf.replace("-", "").replace(".", "")

                # Insere o CPF
                send_keys(driver, (By.ID, "cpfEntregador"), cpf, check_value=False)
                sleep(1)
                driver.find_element(By.ID, "cpfEntregador").send_keys(Keys.ENTER)

                # Define a tabela de documentos em uma variavel
                tabela = driver.find_element(By.XPATH, "//*[@id='tabelaDocumentosGerais']")
                linhas = tabela.find_elements(By.TAG_NAME, "tr")

                # Percorre as linhas da tabela
                for linha in linhas:
                    # Busca as colunas
                    colunas = linha.find_elements(By.TAG_NAME, "td")

                    # Verifica se possui algum documento anexado
                    if linha.text == "NENHUM REGISTRO ENCONTRADO":
                        continue
                    
                    # Verifica se o documento é o dossie
                    if "DOSSIÊ" in linha.text:
                        # Clica no botão de download do dossie
                        colunas[1].click()
                        sleep(2)

                        # Clica em visucalizar o PDF
                        click(driver, (By.ID, "botaoVisualizarPDFMetadado"))
                        sleep(4)

                        driver.switch_to.window(driver.window_handles[-1])
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])

                        # Separa o texto do arquivo em pela "/"
                        textos = linha.text.split("/")

                        # Guarda na váriavel id o valor desejado
                        id = textos[1].split(" ")[1]

                        # Percorre os arquivos da pasta download
                        for nome_arquivo in os.listdir(pasta_download):
                            # Verifica se o arquivo possui o id
                            if id in nome_arquivo:
                                # Prepara ambos os caminhos
                                caminho_antigo = os.path.join(pasta_download, nome_arquivo)
                                caminho_novo = os.path.join(pasta_destino, f"{cpf}.pdf")

                                # Move os arquivos de lugar
                                shutil.move(caminho_antigo, caminho_novo)
                                print(f"Dossiê {cpf} salvo com sucesso! - {index}/{len(df_cpfs)}")
                                break

                        break


    except Exception as e:
        print(e)
        pass
    

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        buscar_dossies()
    
