# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os tipos de ocorrências de afastamento e frequência no RHNet para atualizar a base de dados quando houver novas ocorrências (antes de executar atualizar_tipos_de_ocorrencias_de_afastamento.py)."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import time
from datetime import datetime
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from dotenv import load_dotenv
from selenium.webdriver.common.by import By

# Imports locais
from app.config.config import create_context
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login
from app.utils.pandas_utils import exportar_para_excel

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _buscar_tipos_de_ocorrencia():
    """
    Busca os tipos de ocorrências de frequência e afastamento.
    """

    # Inicia o driver e realiza o login
    driver = iniciar_chrome()
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

    # Entra no RHNet e navega até a página do relatório de ocorrências
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))     
    driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="por Tipo de Ocorrência"]'))
    
    # Seleciona o tipo de ocorrência e pega as ocorrências encontradas
    tipos_de_ocorrencias = []
    for grupo_de_ocorrencia in ["Afastamento", "Frequencia"]:
        
        # Seleciona o grupo
        send_keys(driver, (By.NAME, 'txtMesInicio'), datetime.now().strftime('%m'))
        send_keys(driver, (By.NAME, 'txtAnoInicio'), datetime.now().strftime('%Y'))
        click(driver, (By.NAME, "browser1"))
        switch_to_window(driver, -1)
        click(driver, (By.ID, "TARGET"))
        driver.execute_script("JavaScript:fecha()")
        switch_to_window(driver, 0)
        driver.switch_to.frame(driver.find_element(By.NAME, "principal"))     
        select_option(driver, (By.NAME, "txtCodigoGrupoOcorrencia"), option_text=grupo_de_ocorrencia)
        time.sleep(1)

        # Extrai os tipos de ocorrências
        table_data = get_table_data(driver, (By.XPATH, "/html/body/form/center/div/div[2]/div/div[2]/table/tbody"))
        for tr in table_data:
            tipos_de_ocorrencias.append({
                'codigo': tr[1],
                'grupo_de_ocorrencia': grupo_de_ocorrencia,
                'tipo_de_ocorrencia': tr[2]
            })

    # Finaliza o driver e retorna a resposta
    driver.quit()
    return tipos_de_ocorrencias

    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_tipos_de_ocorrencias() -> dict:
    """
    Busca a folha de pagamento do sistema RHNet.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Buscando tipos de ocorrência.")
    filename = "tmp/tipos_de_ocorrencias_de_frequencia_e_afastamento.xlsx"
    tipos_de_ocorrencias = _buscar_tipos_de_ocorrencia()

    logging.info("Exportando tipos de ocorrências para Excel.")
    exportar_para_excel(tipos_de_ocorrencias, filename)

    logging.info("Tipos de ocorrências extraídas com sucesso.")
    return {"message": "Tipos de ocorrências extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == '__main__':
    app = create_context()
    with app.app_context():
        buscar_tipos_de_ocorrencias()