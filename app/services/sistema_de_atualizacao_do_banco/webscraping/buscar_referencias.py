# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime
import re

# Imports de terceiros
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common import exceptions

# Imports locais
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, wait_for_staleness_or_timeout, switch_to_frame, get_table_data, select_option, send_keys, alert_is_present, remove_implicit_wait_for
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_REFERENCIAS


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_referencias() -> list:
    """
    Extrai as referencias da folha de pagamento visíveis no RHNet.

    Returns:
        list: Lista de dicionários com as referencias.
    """

    # Inicia o driver
    with iniciar_chrome() as driver:
        driver.maximize_window()
        # Realiza o login
        realizar_login(driver)
        # realizar_login_portal_antigo(driver)

        # Entra no RHNet
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

        # Muda para o frame principal
        switch_to_frame(driver, (By.NAME, "principal"))

        # Busca a referência
        span = driver.find_element(By.XPATH, '//*[@id="textoPadraoPaginaInicial"]/p[1]/span[2]').text
        mes = re.search(r'(\w+)', span).group(0).upper()
        ano = re.search(r'(\d{4})', span).group(0)

        # Busca a tabela
        table_data = get_table_data(driver, (By.XPATH, '//*[@id="textoPadraoPaginaInicial"]/div/table/tbody'))[1:]

        # Organiza os dados
        referencias = [
            {
                "mes": mes_para_numero[mes],
                "ano": ano,
                "comparativos_de_diferencas": table_data[0][1],
                "comparativos": table_data[1][1],
                "bloqueios": table_data[2][1],
                "entrega_tesouro": table_data[3][1],
            }
        ]

        # Retorna as referencias
        return referencias
    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_referencias() -> dict:
    """
    Inicia o webscraping, extrai as referencias do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo referencias.")
    referencias = _extrair_referencias()

    logging.info("Exportando referencias para Excel.")
    exportar_para_excel(referencias, PATH_REFERENCIAS)

    logging.info("Referências extraídas com sucesso.")
    return {"message": "Referências extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}