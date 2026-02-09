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
from sqlalchemy import or_
from flask import has_app_context

# Imports locais
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_ESTRUTURAS_SALARIAIS
from app.models.base.Cargo import Cargo
from app.models.base.CargoGrupo import CargoGrupo
from app.models.base.Vinculo import Vinculo

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_estruturas_salariais() -> list:
    """
    Extrai as referencias da folha de pagamento visíveis no RHNet.

    Returns:
        list: Lista de dicionários com as referencias.
    """

    # Inicia um contexto, se não houver
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        app.app_context().push()

    # Inicia o driver
    with iniciar_chrome() as driver:

        # Realiza o login
        realizar_login(driver)

        # Navega para a página de estruturas salariais
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH ,'//*[text()="Nível Salarial"]'))
            
        # Busca os cargos dos professores da SEDUC
        cargos = Cargo.query\
            .join(CargoGrupo, Cargo.cargos_grupos_id == CargoGrupo.id)\
            .filter(CargoGrupo.id == 1, CargoGrupo.tipo == "Cargo Efetivo")\
            .all() 
            
        # Busca o nível salarial dos cargos
        estructuras_salariais = []
        for cargo in cargos:
            
            # Seleciona o cargo
            selectElement = Select(driver.find_element(By.NAME, 'txtEstruturaSalarial'))
            selectElement.select_by_value(str(cargo.id))
            
            # Seleciona o ano e o mês mais recentes
            select_ano = Select(driver.find_element(By.NAME, 'txtAno'))
            select_ano.select_by_index(len(select_ano.options) - 1)
            # Pega o texto da opção selecionada (ex: "2026")
            ano_selecionado = select_ano.first_selected_option.text.strip()

            select_mes = Select(driver.find_element(By.NAME, 'txtMes'))
            select_mes.select_by_index(len(select_mes.options) - 1)
            # Pega o texto da opção selecionada (ex: "Janeiro" ou "01")
            mes_selecionado = select_mes.first_selected_option.text.strip()
            click(driver, (By.XPATH ,'//*[@value="Pesquisar"]'))

            # Verifica por modal de alerta
            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()
                continue
            
            # Busca a tabela
            tabela = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table'))[1:]  # Ignora o cabeçalho

            # Organiza os dados
            estruturas = [{
                    "cargo_id": cargo.id,
                    "letra": table_data[2],
                    "vencimento": table_data[3],
                    "ano": ano_selecionado, # Novo campo
                    "mes": mes_selecionado  # Novo campo
                } for table_data in tabela]
            estructuras_salariais.extend(estruturas)

        # Retorna as referencias
        return estructuras_salariais
    
    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_estruturas_salariais() -> dict:
    """
    Inicia o webscraping, extrai as estruturas salariais do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo estruturas salariais.")
    estruturas_salariais = _extrair_estruturas_salariais()

    logging.info("Exportando estruturas salariais para Excel.")
    exportar_para_excel(estruturas_salariais, PATH_ESTRUTURAS_SALARIAIS)
    
    logging.info("Estruturas salariais extraídas com sucesso.")
    return {"message": "Estruturas salariais extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}