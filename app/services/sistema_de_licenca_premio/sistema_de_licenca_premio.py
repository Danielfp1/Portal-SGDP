# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import List

# Imports de terceiros
from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException, NoSuchElementException

# Imports locais
from app.routes.sistema_de_licenca_premio.mocks.preview_pdf_ficha_de_analise import mock
from app.services.sistema_de_licenca_premio.pdf_builder import build_ficha_de_analise_pdf


################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def gerar_preview_pdf_local_bytes(tamanho: str) -> bytes:
    """Gera bytes do PDF de pré-visualização local (mock). ``tamanho``: p, m ou g."""
    tamanho = (tamanho or "m").strip().lower()
    preview_data = mock.get(tamanho, mock["m"])
    return build_ficha_de_analise_pdf(preview_data)



################################################################################################################################################################################################
# Helpers
################################################################################################################################################################################################

