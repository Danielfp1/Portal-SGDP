# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime
import re

# Imports de terceiros
from sqlalchemy import text
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common import exceptions

# Imports locais
from app.config.db import db
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, wait_for_staleness_or_timeout, switch_to_frame, get_table_data, select_option, send_keys, alert_is_present, remove_implicit_wait_for
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_REFERENCIAS


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_referencias(servidores: list) -> list:
    """
    Extrai as referencias da folha de pagamento visíveis no RHNet e verifica se a folha está aberta.

    Args:
        servidores (list): Vínculos ativos usados para verificar se a folha está aberta.

    Returns:
        list: Lista de dicionários com as referencias.
    """

    # Inicia o driver
    with iniciar_chrome() as driver:
        driver.maximize_window()
        # Realiza o login
        # realizar_login(driver)
        realizar_login_portal_antigo(driver)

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

        # A folha está aberta quando o botão "Alterar" aparece na Consulta Ocorrências. Alguns servidores
        # não aparecem para o usuário logado, então tenta os próximos da lista
        status_folha = None
        for servidor in servidores:

            # Abre a consulta de ocorrências e busca o CPF
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "principal"))
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
            send_keys(driver, (By.NAME, "CPF"), servidor.get("cpf"))
            click(driver, (By.NAME, "Consultar"))

            # O RHNet avisa por alerta quando o servidor não aparece para o usuário logado
            if alert_is_present(driver):
                driver.switch_to.alert.accept()
                continue

            # Seleciona o vínculo e consulta. O select fica desabilitado quando o servidor tem um vínculo só
            select_option(driver, (By.NAME, "codVinculo"), option_value=servidor.get("vinculo"), exception=False, verbose=False)
            click(driver, (By.NAME, "Consultar"))
            if alert_is_present(driver):
                driver.switch_to.alert.accept()

            # Confirma que a tela das ocorrências abriu antes de olhar para o botão
            if not get_table_data(driver, (By.XPATH, '//div[@class="dataTables_scrollBody"]//tbody'), retries=1, exception=False, verbose=False):
                continue

            # Guarda o status e encerra a busca
            status_folha = len(remove_implicit_wait_for(driver, driver.find_elements, By.NAME, "Alterar")) > 0
            break

        # Registra quando nenhum dos servidores apareceu, para a planilha sair sem o status
        if status_folha is None:
            logging.warning("Nenhum dos servidores consultados apareceu no RHNet. A folha não foi verificada.")

        # Organiza os dados
        referencias = [
            {
                "mes": mes_para_numero[mes],
                "ano": ano,
                "comparativos_de_diferencas": table_data[0][1],
                "comparativos": table_data[1][1],
                "bloqueios": table_data[2][1],
                "entrega_tesouro": table_data[3][1],
                "status_folha": status_folha,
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

    # Importação interna para evitar o Circular Import
    from app.config.config import create_context

    # Busca os vínculos ativos usados para verificar se a folha está aberta
    app = create_context()
    with app.app_context():
        servidores = [
            {"cpf": row[0], "vinculo": row[1]}
            for row in db.session.execute(text("""
            SELECT TOP 10
            SGDP_SERVIDORES.CPF,
            SGDP_VINCULOS.VINCULO
            FROM SGDP_VINCULOS
            JOIN SGDP_SERVIDORES
                ON SGDP_SERVIDORES.ID = SGDP_VINCULOS.SERVIDOR_ID
            WHERE SGDP_VINCULOS.VINCULO IS NOT NULL
            AND (
                    SGDP_VINCULOS.DATA_FIM > CAST(GETDATE() AS DATE)
                    OR SGDP_VINCULOS.DATA_FIM IS NULL
                )
            ORDER BY SGDP_VINCULOS.ID ASC;
            """)).fetchall()
        ]

    logging.info("Extraindo referencias.")
    referencias = _extrair_referencias(servidores)

    logging.info("Exportando referencias para Excel.")
    exportar_para_excel(referencias, PATH_REFERENCIAS)

    logging.info("Referências extraídas com sucesso.")
    return {"message": "Referências extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}