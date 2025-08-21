import os
import sys
from urllib import response
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import time
import json
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais



from app.utils.sei_API_utils import requisicao_incluir_portaria_progressao_horizontal


def enviar_portaria(processoSEI, portaria, corpoTexto, descricao, html_path=None):

    # # Default HTML path if not provided # Caminho do documento
    if html_path is None:
        html_path = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    # Read and clean HTML
    with open(html_path, 'r', encoding='utf-8') as file:
        soup = BeautifulSoup(file.read(), 'html.parser')
        for script in soup.find_all('script'):
            script.decompose()
        corpoTexto = ''.join(str(element) for element in soup.body.contents)
        

    response_incluir = requisicao_incluir_portaria_progressao_horizontal(
        idUnidade="15916",
        processo=processoSEI,
        corpoTexto=corpoTexto,
        descricao=descricao,
        numero_portaria=portaria         
    )

    try:
        response_incluir_data = response_incluir.json()
        status_incluir = response_incluir_data.get("status", "").lower()
    except Exception as e:
        return {"status": "error", "message": f"Erro ao processar resposta: {str(e)}"}, 500

    if status_incluir not in ["success", "sucesso"]:
        return {"status": "error", "message": "Não foi possível incluir o documento"}, 500

    return {"status": "success", "message": "Documento criado com sucesso!"}, 200
    