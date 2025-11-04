# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import datetime
import time
import sys

# Imports de terceiros
from flask import session
from selenium.webdriver.common.by import By
from selenium.common import exceptions

# Imports locais
try:
    from app.utils.pandas_utils import exportar_para_excel
    from app.utils.selenium_utils import iniciar_chrome, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
    from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_UNIDADES
    from app.utils.multiprocessing_utils import criar_processos, criar_threads
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.utils.pandas_utils import exportar_para_excel
    from app.utils.selenium_utils import iniciar_chrome, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
    from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_UNIDADES
    from app.utils.multiprocessing_utils import criar_processos, criar_threads

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_unidades() -> list:
    """
    Extrai unidades administrativas. visíveis no RHNet.

    Returns:
        list: Lista de dicionários com informações detalhadas das unidades.
    """

    # Iniciando o driver
    with iniciar_chrome(headless=False) as driver:

        # Realiza login no Expresso
        realizar_login_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        # Acessa o RHNet
        click(driver, (By.XPATH, '//*[text()="RHNet"]'))

        # Entra no frame principal
        driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

        # Clica em Unidades Administrativas
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Unidades Administrativas"]'))

        # Preenche o código do órgão
        send_keys(driver, (By.NAME, "orrhCodg"), "309")

        # Clica em Pesquisar
        click(driver, (By.NAME, "pesquisar"))

        # Aguarda a tabela ser atualizada
        wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"))

        # Extraindo dados da tabela
        table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'))

        # Inicializa lista de unidades
        unidades = []

        # Itera sobre as linhas da tabela
        for row in table_data:
            
            # Inicializa dicionário de unidade
            unidade = \
            {
                'mdl': row[1],
                'nome_folha': row[2],
                'municipio': row[3]
            }

            # Adiciona unidade à lista
            unidades.append(unidade)

        # Retorna lista de unidades
        return unidades


def _extrair_detalhes_unidades(unidades: list, username: str, password: str) -> list:
    """
    Extrai detalhes das unidades administrativas.

    Args:
        unidades (list): Lista de dicionários com informações básicas das unidades.
        username (str): Nome de usuário do Expresso.
        password (str): Senha do Expresso.

    Returns:
        list: Lista de dicionários com informações detalhadas das unidades.
    """

    # Iniciando o driver
    driver = iniciar_chrome(headless=False)

    # Realiza login no Expresso
    realizar_login_with_credentials(driver, username, password)

    # Acessa o RHNet
    click(driver, (By.XPATH, '//*[text()="RHNet"]'))

    # Entra no frame principal
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

    # Clica em Unidades Administrativas
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Unidades Administrativas"]'))

    # Preenche o código do órgão
    send_keys(driver, (By.NAME, "orrhCodg"), "309")

    # Itera sobre as unidades
    for unidade in unidades:

        logging.info(f"Extraindo detalhes da unidade: {unidade['mdl']} - {unidade['nome_folha']}")

        # Inicializa flag de sucesso
        sucesso = False

        while not sucesso:

            try:

                # Limpa o filtro de pesquisa
                clear(driver, (By.NAME, "descPesquisa"))

                # Procura unidade pelo nome
                send_keys(driver, (By.NAME, "descPesquisa"), unidade['nome_folha'])

                # Clica em Pesquisar
                click(driver, (By.NAME, "pesquisar"))

                try:

                    # Aguarda a tabela ser atualizada
                    wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"))

                    # Busca unidade
                    click(driver, (By.XPATH, f'//*[text()="{unidade['mdl']}"]/preceding-sibling::td/input'), verbose=False)

                except (exceptions.UnexpectedAlertPresentException, exceptions.NoSuchElementException):

                    # Fecha alerta de erro
                    if alert_is_present(driver):
                        driver.switch_to.alert.accept()

                    # Limpa o filtro
                    clear(driver, (By.NAME, "descPesquisa"))

                    # Confirma pesquisa sem filtro
                    click(driver, (By.NAME, "pesquisar"))

                    # Aguarda a tabela ser atualizada
                    wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"))

                    # Busca unidade
                    click(driver, (By.XPATH, f'//*[text()="{unidade['mdl']}"]/preceding-sibling::td/input'))

                # Clica em Consultar
                click(driver, (By.XPATH, '//*[@value="Consultar"]'), verbose=False)

                # Busca a unidade superior
                unidade['unidade_superior'] = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')

                # Adiciona verificação para a unidade superior. A única unidade sem unidade superior é o Gabinete do Secretário de MDL 405.
                if unidade['unidade_superior'] == '' and unidade['mdl'] != '405':
                    while not unidade['unidade_superior']:
                        logging.info(f"Unidade superior não encontrada para a unidade {unidade['mdl']}. Tentando novamente.")
                        time.sleep(1)
                        unidade['unidade_superior'] = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')

                # Busca outros dados
                unidade['responsavel'] = driver.find_element(By.NAME, 'nomeResponsavel').get_attribute('value')

                # Clica em OK
                sucesso = True

                # Clica em OK
                click(driver, (By.XPATH, '//*[@value="OK"]'))

            except:

                # Loga erro inesperado
                logging.info(f"Erro ao extrair detalhes da unidade: {unidade['mdl']}. Tentando novamente.")

                # Fecha o driver
                driver.quit()

                # Iniciando o driver
                driver = iniciar_chrome()

                # Realiza login no Expresso
                realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

                # Acessa o RHNet
                click(driver, (By.XPATH, '//*[text()="RHNet"]'))

                # Entra no frame principal
                driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

                # Clica em Unidades Administrativas
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Unidades Administrativas"]'))

                # Preenche o código do órgão
                send_keys(driver, (By.NAME, "orrhCodg"), "309")

    # Fecha o driver
    driver.quit()

    # Retorna lista de unidades
    return unidades


# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================    


def buscar_unidades() -> dict:
    """
    Função principal do script.

    Realiza a extração de informações das unidades administrativas e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """
    
    logging.info("Extraindo unidade administrativas.")
    unidades = _extrair_unidades()

    logging.info("Extraindo detalhes das unidades administrativas.")
    unidades = criar_processos(_extrair_detalhes_unidades, unidades, 12, args={"username": os.getenv("usuario_Expresso"), "password": os.getenv("senha_Expresso")})
    
    logging.info("Exportando unidades para Excel.")
    exportar_para_excel(unidades, PATH_UNIDADES)

    logging.info("Unidades extraídas com sucesso.")
    return {"message": "Unidades extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


# ==================================================================================================================================================================
# Execução do script
# ==================================================================================================================================================================

if __name__ == "__main__":
    app = create_context()
    buscar_unidades()

