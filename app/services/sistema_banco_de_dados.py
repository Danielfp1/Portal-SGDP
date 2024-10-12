from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import UnexpectedAlertPresentException

from app.config.db import db

# from app.config.config import config

def get_tables_data() -> list:
    """
    Retorna uma lista com o nome de todas as tabelas do banco de dados e os 10 primeiros registros de cada uma.

    Returns:
        list List[{tabela: str, dados: list}]: Lista com o nome de todas as tabelas do banco de dados e os 10 primeiros registros de cada uma.
    """
    
    # Obtém a lista de tabelas
    tables = db.Model.metadata.sorted_tables

    # Dicionário para armazenar alguns dados de cada tabela
    table_data = []
    for table in tables:

        # Obtém os 10 primeiros registros de cada tabela
        data = db.session.query(db.Model.metadata.tables[table.name]).limit(10).all()

        # Adiciona o nome da tabela e os dados obtidos ao dicionário
        table_data.append({"tabela": table.name, "dados": data, "colunas": table.columns.keys()})

    # Retorna o dicionário
    return table_data


def get_webscraping_info() -> dict:
    """
    Retorna um dicionário com informações para a página de webscraping.

    Returns:
        dict: Dicionário com informações para a página de webscraping.
    """
    
    # Dicionário com informações sobre os webscrapings
    webscrapings = [
        {"nome": "Unidades", "descricao": "Busca todas as unidades visíveis no RHNet.", "service": "buscar_unidades", "funcao": "buscar_unidades()"},
        {"nome": "Escola estrutura", "descricao": "Busca Escola Estrutura.xlsx no Goiás 360 para buscar algumas informações extras sobre as unidades.", "service": "buscar_escola_estrutura", "funcao": "buscar_escola_estrutura()"},
        {"nome": "Analítico", "descricao": "Busca o relatório analítico de modulação no Goiás 360.", "service": "buscar_analitico", "funcao": "buscar_analitico()"},
        {"nome": "Rubricas", "descricao": "Busca as rubricas visíveis no RHNet.", "service": "buscar_rubricas", "funcao": "buscar_rubricas()"},
        {"nome": "Arquivo geral", "descricao": "Busca o arquivo geral dos servidores e pessoas sem vínculo (estagiários) para o mês atual no RHNet.", "service": "buscar_folha", "funcao": "buscar_folha()"},
        {"nome": "Cargos", "descricao": "Busca todos os cargos visíveis no RHNet.", "service": "buscar_cargos", "funcao": "buscar_cargos()"},
        {"nome": "Funções", "descricao": "Busca as funções registradas na modulação.", "service": "buscar_funcoes", "funcao": "buscar_funcoes()"},
    ]

    # Retorna o dicionário
    return webscrapings

def get_update_info() -> dict:
    
    atualizacoes = [
        {"descricao": "Cargos", "tabelas": ["SGDP_CARGOS", "SGDP_CARGOS_GRUPOS"]},
        {"descricao": "Unidades", "tabelas": ["SGDP_UNIDADES", "SGDP_UNIDADES_HISTORICO", "SGDP_COORDENACOES_REGIONAIS", "SGDP_MUNICIPIOS", ]},
        {"descricao": "Grupos", "tabelas": ["SGDP_GRUPOS", "SGDP_GRUPOS_PERMISSOES"]},
        {"descricao": "Permissões", "tabelas": ["SGDP_PERMISSOES"]},
        {"descricao": "Configurações", "tabelas": ["SGDP_CONFIGURACOES"]}
    ]

    # Retorna o dicionário
    return atualizacoes


def buscar_unidades() -> list:
    """
    Busca todas as unidades visíveis no RHNet.

    Returns:
        list: Lista com todas as unidades visíveis no RHNet.
    """
    
    # Inicializa o driver na página de login do Expresso
    driver = webdriver.Chrome()
    driver.implicitly_wait(5)
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Realiza o login
    # driver.find_element(By.ID, "usernameUserInput").send_keys(config["EXPRESSO_USERNAME"])
    # driver.find_element(By.ID, "password").send_keys(config["EXPRESSO_PASSWORD"])
    driver.find_element(By.XPATH, '//*[text()="Continuar"]').click()

    # Acessa a página de unidades administrativas
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    driver.execute_script('arguments[0].click();', WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Unidades Administrativas"]'))))
    driver.find_element(By.NAME, "orrhCodg").send_keys("309")
    driver.find_element(By.NAME, "pesquisar").click()