# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports locais
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, consultar_ocorrencias_
from app.utils.expresso_utils import realizar_login
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, send_keys, clear
from app.utils.log_utils import registrar_log

# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

def incluir_rhnet (data): 
    
    with iniciar_chrome() as driver:

        # Acessar o sistema Expresso
        realizar_login(driver)

        # Acessar o sistema RHNet
        acessar_rhnet(driver)

        for processo in data['data']:
            if not processo['porcentagem'] == "40%":
                for vinculo in processo['vinculos']:
                    consultar_ocorrencias_(driver, processo['cpf'], vinculo['vinculo'])
                    
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}