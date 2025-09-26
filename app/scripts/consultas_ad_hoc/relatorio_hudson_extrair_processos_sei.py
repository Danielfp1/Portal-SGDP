# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
import time
import requests
from IPython.display import clear_output
from multiprocessing import Process, Queue
from queue import Empty

# Imports de terceiros
from dotenv import load_dotenv
from flask import session, has_app_context
from selenium.webdriver.common.by import By
from selenium.common import exceptions
from sqlalchemy import func, text
import xlwings as xw
import pandas as pd

# Imports locais
try:
    from app.config.config import create_context, configure_dotenv
    from app.config.db import db
    from app.utils.pandas_utils import exportar_para_excel
    from app.utils.selenium_utils import *
    from app.utils.mdl_utils import *
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.utils.sei_utils import realizar_login_with_credentials, get_unidades_usuario, trocar_unidade, buscar_processos_abertos_unidade
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context, configure_dotenv
    from app.config.db import db
    from app.utils.pandas_utils import exportar_para_excel
    from app.utils.selenium_utils import *
    from app.utils.mdl_utils import *
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.utils.sei_utils import realizar_login_with_credentials, get_unidades_usuario, trocar_unidade, buscar_processos_abertos_unidade


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_processos_abertos_unidade_multiprocessing(unidades: list, user: str, password: str, result_queue: Queue):
    """Busca os processos abertos em cada unidade usando multiprocessing."""

    try:

        # Inicia o SEI
        driver = iniciar_chrome(implicit_wait=10)
        realizar_login_with_credentials(driver, user, password)

        # Busca os processos abertos em cada unidade
        for unidade in unidades:
            processos = buscar_processos_abertos_unidade(driver, unidade)
            result_queue.put((unidade, processos))

    finally:
        driver.quit()

    # Finaliza o processo
    return

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


if __name__ == "__main__":

    # Configura o ambiente
    if not has_app_context():
        app = create_context()
    #     ctx = app.app_context()
    #     ctx.push()

    # # Inicia o SEI
    # driver = iniciar_chrome(implicit_wait=10)
    # realizar_login_with_credentials(driver, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'))

    # # Verifica as unidades habilitadas para o usuário
    # unidades = get_unidades_usuario(driver)
    # driver.quit()

    # Busca os processos abertos em cada unidade
    result_queue = Queue()

    # # Inicia um processo
    # suca = Process(target=buscar_processos_abertos_unidade_multiprocessing, args=(["SEDUC/SUCA-06627"], os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'), result_queue))
    # suca.start()

    # # Inicia um processo
    # suap = Process(target=buscar_processos_abertos_unidade_multiprocessing, args=(["SEDUC/SUAP-06631"], os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'), result_queue))
    # suap.start()

    # # Remove a SUCA e a SUAP da lista para rodar em paralelo
    # unidades = [u["sigla"] for u in unidades if u['sigla'] not in ["SEDUC/SUCA-06627", "SEDUC/SUAP-06631"]]
    # p = Process(target=buscar_processos_abertos_unidade_multiprocessing, args=(unidades, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'), result_queue))
    # p.start()

    # # Espera os processos terminarem
    # p.join()
    # suca.join()
    # suap.join()


    # Inicia um processo
    coate2 = Process(target=buscar_processos_abertos_unidade_multiprocessing, args=(["SEDUC/COATE-21129"], os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'), result_queue))
    coate2.start()
    coate2.join()

    # Organiza os dados em um dataframe
    df_processos = pd.DataFrame()
    # while True:

    #     # Pega os resultados da fila
    #     unidade, processos = result_queue.get()
    #     df_temp = pd.DataFrame(processos)
    #     df_temp['unidade'] = unidade
    #     df_processos = pd.concat([df_processos, df_temp], ignore_index=True)
    #     logging.info(f"Unidade: {unidade} - Processos abertos: {len(processos)}")

    #     # Verifica se a fila está vazia
    #     if result_queue.empty():
    #         break

    # # Exporta para Excel
    # df_processos.to_excel(os.path.join(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Processos\Processos Abertos", f'Processos {datetime.now().strftime("%d-%m-%Y")}.xlsx'), index=False)