# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import time
import logging

# Imports locais
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear
from app.utils.log_utils import registrar_log

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from app.utils.sgg_utils import extrair_dados_tabela_funcionarios_sgg, login_sgg, acessar_primeiro_servidor_e_extrair_setores

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

driver = None

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def importar_servidores_service(codigo_estabelecimento: str) -> list: 
    """Importa os servidores do sistema SGG."""

    global driver

    # Inicia o driver se ele não estiver iniciado
    if not driver:
        driver = iniciar_chrome()
        login_sgg(driver)

    # Extrai os dados da tabela de funcionários
    servidores = extrair_dados_tabela_funcionarios_sgg(driver, codigo_estabelecimento)

    return servidores

def importar_setores_service(codigo_estabelecimento: str) -> list:
    """Importa os setores do sistema SGG."""

    global driver

    # Inicia o driver se ele não estiver iniciado
    if not driver:
        driver = iniciar_chrome()
        login_sgg(driver)

    # Extrai os dados da tabela de funcionários
    setores = acessar_primeiro_servidor_e_extrair_setores(driver, codigo_estabelecimento)

    return setores