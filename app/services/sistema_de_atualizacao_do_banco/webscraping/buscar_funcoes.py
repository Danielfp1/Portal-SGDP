# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import time
from datetime import datetime

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_driver, click, click_on_invisible_element
from app.utils.mdl_utils import realizar_login
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_FUNCOES


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _acessar_pagina_funcoes(driver: webdriver.Chrome) -> None:
    """
    Navega até a página de funções no sistema MDL.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
    """

    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Manter Funções"]'))
    click(driver, (By.ID, 'cphFuncionalidade_btnListar'))


def _extrair_funcoes(driver: webdriver.Chrome, funcoes: list) -> tuple:
    """
    Extrai as funções da tabela na página atual.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        funcoes (list): Lista de funções extraídas.

    Returns:
        tuple: Um DataFrame com as funções extraídas e o texto da primeira linha da tabela.
    """

    # Extrai as linhas da tabela
    rows = driver.find_elements(By.XPATH, "//*[@id='cphFuncionalidade_gdvListagem']/tbody/tr")[:10]
    first_row = rows[0].text

    # Itera sobre as linhas da tabela
    for row in rows:

        # Extrai as informações da linha
        cells = row.find_elements(By.TAG_NAME, "td")

        # Ignora linhas vazias
        if cells[1].text == '...':
            continue

        # Cria um dicionário com as informações da função
        funcao = \
        {
            'id': int(cells[1].text),
            'descricao': cells[2].text,
            'classificacao': cells[3].text,
            'data_inicio_da_vigencia': datetime.strptime(cells[4].text, "%d/%m/%Y").strftime("%Y-%m-%d"),
            'data_fim_da_vigencia': datetime.strptime(cells[5].text, "%d/%m/%Y").strftime("%Y-%m-%d") if cells[5].text != ' ' else None
        }

        # Verifica se a função já existe na lista
        f = next((f for f in funcoes if f['id'] == funcao['id']), None)

        # Se a função já existe, atualiza os dados
        if f:
            f['descricao'] = funcao['descricao']
            f['classificacao'] = funcao['classificacao']
            f['data_fim_da_vigencia'] = funcao['data_fim_da_vigencia']
            continue

        # Adiciona a função à lista
        funcoes.append(funcao)

    # Retorna as funções e o texto da primeira linha
    return first_row


def _navegar_para_proxima_pagina(driver: webdriver.Chrome, proxima_pagina: int, first_row: str) -> int:
    """
    Navega para a próxima página da tabela e verifica se a página foi atualizada corretamente.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        proxima_pagina (int): Número da página a ser acessada.
        first_row (str): Conteúdo da primeira linha da página anterior.

    Returns:
        bool: True se ainda houver páginas a serem navegadas, False caso contrário.
    """

    try:
        # Tenta clicar no link da próxima página
        click(driver, (By.XPATH, f'//a[contains(text(),"{proxima_pagina}")]'), verbose=False)
    
    except NoSuchElementException:
        # Se não houver link para a próxima página, clica nos três pontos (próxima página)
        tres_pontos = driver.find_elements(By.XPATH, f'//a[contains(text(),"...")]')
        
        # Se houver apenas um link para os três pontos, mas não for a última página, retorna -1
        if len(tres_pontos) == 1 and proxima_pagina != 11:
            return -1
        
        # Se houver mais de um link para os três pontos, clica no último
        tres_pontos[-1].click()

    # Aguarda a tabela ser atualizada
    while True:
        time.sleep(1)

        # Verifica se a tabela foi atualizada
        try:
            if driver.find_element(By.XPATH, "//*[@id='cphFuncionalidade_gdvListagem']/tbody/tr[1]").text != first_row: # Compara o texto da primeira linha para verificar se a tabela foi atualizada
                break
        except StaleElementReferenceException:
            pass

    # Incrementa o número da próxima página
    proxima_pagina += 1

    # Retorna o número da próxima página
    return proxima_pagina


# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_funcoes() -> dict:
    """
    Busca as funções dos servidores no RHNet.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    # Inicia o driver
    with iniciar_driver() as driver:

        # Realiza o login
        realizar_login(driver)

        # Acessa a página de funções
        _acessar_pagina_funcoes(driver)

        # Coleta as funções
        funcoes = []
        proxima_pagina = 2
        while proxima_pagina != -1:
            first_row = _extrair_funcoes(driver, funcoes)
            proxima_pagina = _navegar_para_proxima_pagina(driver, proxima_pagina, first_row)

        # Finaliza o driver
        driver.quit()

        # Exporta as funções para um arquivo Excel
        exportar_para_excel(funcoes, PATH_FUNCOES)

        # Retorna uma resposta
        return {"message": "Funções extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}