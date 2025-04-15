# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports locais
import calendar
from datetime import datetime, timedelta
import time
import logging
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, tirar_print_contracheque
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear
from app.utils.log_utils import registrar_log

# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

def tirar_print(data: list):
    """
    Função utilizada para tirar um print da tela do contracheque online
    """

    with iniciar_chrome() as driver:

        try:
            # Acessar o sistema Expresso
            realizar_login_with_credentials(driver, os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"))

            # Acessar o sistema RHNet
            acessar_rhnet(driver) 

            for vinculo in data:
                
                # Caminha para salvar o os documentos e prints
                caminho = f"Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA\CONTRACHEQUES\{vinculo['nome']}_{vinculo['vinculo']}"

                # Tira o print do contracheque daquele vinculo
                tirar_print_contracheque(driver, vinculo['cpf'], vinculo['vinculo'], caminho)

        except Exception as e:
            # Se der erro, registrar o erro no log
            return {"status": "error", "message": str(e)}
                                               
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}