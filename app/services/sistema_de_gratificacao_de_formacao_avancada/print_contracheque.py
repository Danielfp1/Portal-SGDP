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
from app.utils.exceptions import ErroTirarPrintContracheque
from app.utils.formatacoes_utils import formatar_data_referencia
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
        
        caminho_base = "Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA\CONTRACHEQUES"
        
        try:
            # Acessar o sistema Expresso
            realizar_login_with_credentials(driver, os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"))

            # Acessar o sistema RHNet
            acessar_rhnet(driver) 

            for vinculo in data:
                
                # Recebe o mês de referência formatado
                mes_ref = formatar_data_referencia(vinculo['ref_pagamento'])
                
                # Cria o caminho completo para o mês de referência
                caminho_mes = os.path.join(caminho_base, mes_ref)
                
                # Verifica e cria o diretório se não existir
                os.makedirs(caminho_mes, exist_ok=True)
                
                # Caminho completo para salvar os arquivos
                caminho_arquivo = os.path.join(caminho_mes, f"{vinculo['nome']}_{vinculo['vinculo']}.png")

                # Tira o print do contracheque daquele vinculo
                tirar_print_contracheque(driver, vinculo['cpf'], vinculo['vinculo'], caminho_arquivo)

        except Exception as e:
            raise ErroTirarPrintContracheque()
                                               
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}