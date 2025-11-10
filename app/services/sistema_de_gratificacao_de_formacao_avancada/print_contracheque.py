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
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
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
        
        caminho_base = r"Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA\CONTRACHEQUES"
        
        try:
            # Acessar o sistema Expresso
            realizar_login_with_credentials(driver, os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"))

            # Acessar o sistema RHNet
            acessar_rhnet(driver) 

            for vinculo in data:
                
                # Cria o caminho completo para o mês de referência
                caminho_mes = os.path.join(caminho_base, vinculo['ref_pagamento'])
                
                # Verifica e cria o diretório se não existir
                os.makedirs(caminho_mes, exist_ok=True)
                
                # Caminho completo para salvar os arquivos
                caminho_arquivo = os.path.join(caminho_mes, f"{vinculo['nome']}_{vinculo['vinculo']}.jpeg")

                
                # Tira o print da ocorrência da gratificação
                ocorrencia = buscar_ocorrencias_por_valor(driver, vinculo['cpf'], vinculo['vinculo'], Tipo_de_Ocorrencia=f"Gratificação de Formação Avançada - {vinculo['porcentagem'] if vinculo['porcentagem'] != '10%' else '50%'}", Data_de_Termino='-', Data_de_Invalidacao="-")

                if ocorrencia:
                    # Pega sempre a ocorrência na posição [0] já que só deve existir uma dessa no sistema
                    click(driver, (By.XPATH, f'//input[@type="radio" and @value="{ocorrencia[0]['Identificador']}"]'))
                    click(driver, (By.NAME, "Alterar"))
                    time.sleep(2)
                    driver.switch_to.window(driver.window_handles[-1])
                    
                    # Salva o print da tela
                    driver.save_screenshot(caminho_arquivo)
        except Exception as e:
            raise ErroTirarPrintContracheque()
                                               
    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}