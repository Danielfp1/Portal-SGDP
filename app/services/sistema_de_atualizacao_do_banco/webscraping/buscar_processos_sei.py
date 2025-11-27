# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
import time

# Imports de terceiros
import pandas as pd

# Imports locais
try:
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import *
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_PROCESSOS_SEI
    from app.utils.pandas_utils import exportar_para_excel
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import *
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_PROCESSOS_SEI
    from app.utils.pandas_utils import exportar_para_excel

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_processos_sei():

    # Inicia o SEI
    driver = iniciar_chrome(implicit_wait=10)
    realizar_login_with_credentials(driver, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'))

    # Verifica as unidades habilitadas para o usuário
    try:
        unidades = get_unidades_usuario(driver)
    except Exception as e:
        verificar_por_aviso(driver)
        unidades = get_unidades_usuario(driver)

    # Inicia a extração dos processos abertos nas unidades habilitadas para o usuário
    start_time = time.time()
    processos_unidades = {}
    for unidade in unidades:

        # Reinicia o driver a cada 10 minutos para reiniciar a sessão do SEI
        if time.time() - start_time > 10 * 60:
            driver.quit()
            driver = iniciar_chrome(implicit_wait=10)
            realizar_login_with_credentials(driver, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'))
            start_time = time.time()

        # Extrai os processos abertos da unidade
        processos = buscar_processos_abertos_unidade(driver, unidade['sigla'])
        processos_unidades[unidade['sigla']] = processos
        logging.info(f"Unidade: {unidade['sigla']} - Processos abertos: {len(processos)}")

    # Organiza os dados em um dataframe
    df_processos = pd.DataFrame()
    for unidade, processos in processos_unidades.items():
        df_temp = pd.DataFrame(processos)
        df_temp['unidade'] = unidade
        df_processos = pd.concat([df_processos, df_temp], ignore_index=True)
    
    return df_processos


def buscar_processos_sei() -> dict:
    """
    Inicia o webscraping, extrai as referencias do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo referencias.")
    processos = _extrair_processos_sei()

    logging.info("Exportando processos para Excel.")
    processos.to_excel(PATH_PROCESSOS_SEI, index=False)
    processos.to_excel(os.path.join(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Processos\Processos Abertos", f'Processos {datetime.now().strftime("%d-%m-%Y")}.xlsx'), index=False)

    logging.info("Processos extraídos com sucesso.")
    return {"message": "Processos extraídos com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}