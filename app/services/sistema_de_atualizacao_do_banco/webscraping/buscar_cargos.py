# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime

# Imports de terceiros
from selenium.webdriver.common.by import By

# Imports locais
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_firefox, click, click_on_invisible_element, switch_to_frame, get_table_data, wait_for_staleness_or_timeout, select_option
from app.utils.expresso_utils import realizar_login

from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS, PATH_CARGOS_GRUPOS


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_cargos() -> tuple:
    """
    Extrai os cargos visíveis no RHNet.

    Returns:
        tuple: Cargos e grupos de cargos extraídos.
    """

    # Inicia o driver
    with iniciar_firefox() as driver:

        # Realiza o login
        realizar_login(driver)

        # Entra no RHNet
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

        # Muda para o frame principal
        switch_to_frame(driver, (By.NAME, "principal"))

        # Navega até a página de consulta de cargos
        click_on_invisible_element(driver, (By.XPATH, '(//*[text()="Cargo"])[2]'))

        # Seleciona a situação "Todos"
        select_option(driver, (By.NAME, 'txtSituacao'), option_text='Todos')

        # Abre a janela de grupos de cargos
        click(driver, (By.NAME, 'consultarGC'))

        # Muda de janela
        driver.switch_to.window(driver.window_handles[-1])

        # Extrai os dados da tabela de grupos de cargos
        table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'))

        # Inicializa a lista de grupos de cargos
        grupos_de_cargos = []

        # Itera sobre as linhas da tabela para buscar os grupos de cargo
        for row in table_data:

            # Cria um dicionário com as informações do grupo
            grupo = \
            {
                'id': int(row[1]),
                'descricao': row[2],
                'tipo': row[3],
                'categoria_trabalhador': row[4],
                'unidade_de_pagamento': row[5],
                'tipo_de_contrato_de_trabalho': row[6],
                'regime_previdencia': row[7],
                'status': row[8]
            }

            # Adiciona o grupo à lista
            grupos_de_cargos.append(grupo)

        # Fecha a janela de grupos de cargos
        driver.close()

        # Volta para a janela principal
        driver.switch_to.window(driver.window_handles[0])

        # Volta para o frame principal
        switch_to_frame(driver, (By.NAME, "principal"))

        # Inicializa as listas de cargos e grupos de cargos
        cargos = []

        # Itera sobre os grupos de cargos para buscar os cargos
        for grupo in grupos_de_cargos:

            # verifica o numero de janelas pois a janela de consulta de grupos de cargos pode não abrir corretamente
            while len(driver.window_handles) == 1:
            
                # Abre a janela de consulta de grupos de cargos para selecionar o grupo
                click(driver, (By.NAME, 'consultarGC'))

            # Muda de janela
            driver.switch_to.window(driver.window_handles[-1])

            # Seleciona o grupo
            click(driver, (By.XPATH, f'//*[text()="{grupo["id"]}"]/preceding-sibling::td/input'), delay=0.1)

            # Confirma
            click(driver, (By.XPATH, '//*[@value="OK"]'))

            # Retorna para a janela principal
            driver.switch_to.window(driver.window_handles[0])

            # Retorna para o frame principal
            switch_to_frame(driver, (By.NAME, "principal"))

            # Seleciona a situação "Todos"
            select_option(driver, (By.NAME, 'txtSituacao'), option_text='Todos')

            # Consulta os cargos do grupo
            click(driver, (By.XPATH, '//*[@value="Pesquisar"]'))

            # Extrai os dados da tabela de cargos
            table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div[2]/div[2]/div/div[2]/table/tbody'))

            # Itera sobre as linhas da tabela para buscar os cargos
            for row in table_data:

                # Ignora tabelas com "Nenhum registro disponível"
                if len(row) == 1:
                    continue

                # Inicializa o dicionário do cargo
                cargo = \
                {
                    'id': row[1],
                    'cargos_grupos_id': grupo['id'],
                    'descricao': row[2],
                    'estrutura_salarial': row[4],
                    'jornada_de_trabalho': row[5],
                    'simbolo': row[6],
                    'data_de_extincao': datetime.strptime(row[7], '%d/%m/%Y').strftime('%Y-%m-%d') if row[7] != '-' else None
                }

                # Adiciona o cargo à lista
                cargos.append(cargo)

            # Busca elemento que será utilizado para verificar se a página foi atualizada
            element = driver.find_element(By.NAME, 'codigoGrupoCargo')

            # Limpa o grupo
            click(driver, (By.XPATH, '//*[@value="Limpar"]'))

            # Aguarda a página ser atualizada
            wait_for_staleness_or_timeout(driver, None, element, 2)

        # Retorna os cargos e grupos de cargos
        return cargos, grupos_de_cargos


# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_cargos() -> dict:
    """
    Inicia o webscraping, extrai os grupos de cargos e os cargos, e exporta os dados para arquivos Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo cargos.")
    cargos, grupos_de_cargos = _extrair_cargos()

    logging.info("Exportando cargos para Excel.")
    exportar_para_excel(grupos_de_cargos, PATH_CARGOS_GRUPOS)
    exportar_para_excel(cargos, PATH_CARGOS)

    logging.info("Cargos extraídos com sucesso.")
    return {"message": "Cargos extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}