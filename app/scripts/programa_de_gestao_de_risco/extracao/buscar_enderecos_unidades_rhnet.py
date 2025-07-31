# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from flask import session
from selenium.webdriver.common.by import By
from selenium.common import exceptions

# Imports locais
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
        realizar_login(driver)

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

    # Clica em Pesquisar
    click(driver, (By.NAME, "pesquisar"))

    # Itera sobre as unidades
    for unidade in unidades:

        logging.info(f"Extraindo detalhes da unidade: {unidade['mdl']} - {unidade['nome_folha']}")

        # Inicializa flag de sucesso
        sucesso = False

        while not sucesso:

            try:

                # Busca unidade
                click(driver, (By.XPATH, f'//*[text()="{unidade['mdl']}"]/preceding-sibling::td/input'), verbose=False)

                # Clica em Consultar
                click(driver, (By.XPATH, '//*[@value="Consultar"]'), verbose=False)

                # Busca a unidade superior
                unidade['unidade_superior'] = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')

                # Busca o endereço
                unidade['tipo logradouro'] = driver.find_element(By.NAME, 'txtDescricaoTipoLogradouro').get_attribute('value')
                unidade['logradouro'] = driver.find_element(By.NAME, 'txtDescricaoLogradouro').get_attribute('value')
                unidade['numero'] = driver.find_element(By.NAME, 'txtNumero').get_attribute('value')
                unidade['complemento'] = driver.find_element(By.NAME, 'txtComplemento').get_attribute('value')
                unidade['quadra'] = driver.find_element(By.NAME, 'txtQuadra').get_attribute('value')
                unidade['lote'] = driver.find_element(By.NAME, 'txtLote').get_attribute('value')
                unidade['bairro'] = driver.find_element(By.NAME, 'txtDescricaoBairro').get_attribute('value')
                unidade['cep'] = driver.find_element(By.NAME, 'txtCEP').get_attribute('value')
                unidade['municipio'] = driver.find_element(By.NAME, 'txtDescricaoMunicipio').get_attribute('value')
                unidade['uf'] = driver.find_element(By.NAME, 'txtUF').get_attribute('value')
                unidade['telefone'] = driver.find_element(By.NAME, 'telefone').get_attribute('value')
                unidade['status'] = driver.find_element(By.NAME, 'ativo').get_attribute('value')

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
    unidades = criar_processos(_extrair_detalhes_unidades, unidades, 5, args={"username": os.getenv("usuario_Expresso"), "password": os.getenv("senha_Expresso")})
    
    logging.info("Exportando unidades para Excel.")
    exportar_para_excel(unidades, PATH_UNIDADES)

    logging.info("Unidades extraídas com sucesso.")
    return {"message": "Unidades extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}

if __name__ == "__main__":
    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        buscar_unidades()