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
from sqlalchemy import or_, and_
from flask import has_app_context

# Imports locais
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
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
    """

    # Inicia um contexto, se não houver
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        app.app_context().push()

    # Inicia o driver
    with iniciar_chrome() as driver:
        driver.maximize_window()
        # Realiza o login
        # realizar_login(driver)
        realizar_login_portal_antigo(driver)

        # Navega para a página de estruturas salariais
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH ,'//*[text()="Nível Salarial"]'))
            
        # Busca os cargos dos professores da SEDUC
        cargos = Cargo.query\
            .join(CargoGrupo, Cargo.cargos_grupos_id == CargoGrupo.id)\
            .filter(
                or_(
                    and_(CargoGrupo.id == 1, CargoGrupo.tipo == "Cargo Efetivo"),
                    CargoGrupo.id.in_([6, 12, 19])
                )
            )\
            .all()
            
            # .filter(CargoGrupo.id == 1, CargoGrupo.tipo == "Cargo Efetivo")\
        # Busca o nível salarial dos cargos
        estructuras_salariais = []
        for cargo in cargos:
            
            # Seleciona o cargo
            # selectElement = Select(driver.find_element(By.NAME, 'txtEstruturaSalarial'))
            # selectElement.select_by_value(str(cargo.id))

           # Seleciona o cargo
            selectElement = Select(driver.find_element(By.NAME, 'txtEstruturaSalarial'))
            
            try:
                # Searches by the exact visible text in the dropdown
                selectElement.select_by_visible_text(cargo.descricao)
            except exceptions.NoSuchElementException:
                # If the name in your DB doesn't exactly match the RHNet dropdown, it skips and logs it
                logging.warning(f"Cargo '{cargo.descricao}' not found in the RHNet dropdown. Skipping...")
                continue
            
            # --- CORREÇÃO AQUI ---
            
            # 1. Encontra o elemento SELECT do Ano
            ano_element = driver.find_element(By.NAME, 'txtAno')
            ano_select = Select(ano_element)
            
            # 2. Seleciona o último índice (mais recente)
            ano_select.select_by_index(len(ano_select.options) - 1)
            
            # Re-busca o elemento para garantir que não está "stale"
            ano_element_refresh = driver.find_element(By.NAME, 'txtAno')
            ano_select_refresh = Select(ano_element_refresh)

            # 3. Pega o texto APENAS da opção selecionada e limpa espaços
            ano_value = ano_select_refresh.first_selected_option.text.strip()

            # 3. Seleciona o MÊS
            # Mesmo processo para garantir segurança
            mes_element = driver.find_element(By.NAME, 'txtMes')
            mes_select = Select(mes_element)
            mes_select.select_by_index(len(mes_select.options) - 1)
            
            # Re-busca para leitura (caso o select do mês tenha dado refresh)
            mes_element_refresh = driver.find_element(By.NAME, 'txtMes')
            mes_select_refresh = Select(mes_element_refresh)
            mes_value = mes_select_refresh.first_selected_option.text.strip()
            
            # ---------------------

            click(driver, (By.XPATH ,'//*[@value="Pesquisar"]'))

            # Verifica por modal de alerta
            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()
                continue
            
            # Busca a tabela
            tabela_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table'))
            
            # Verifica se a tabela retornou dados antes de tentar fatiar
            if not tabela_data or len(tabela_data) <= 1:
                continue
                
            tabela = tabela_data[1:]  # Ignora o cabeçalho

            # Organiza os dados
            estruturas = [{
                    "cargo_id": cargo.id,
                    "letra": table_data[2],
                    "vencimento": table_data[3],
                    "ano": ano_value, # Valor limpo (ex: "2025")
                    "mes": mes_value  # Valor limpo (ex: "01")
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