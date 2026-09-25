import re
import os
import json
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from app.utils.selenium_utils import switch_to_frame
import time
from app.utils.sei_utils import click, send_keys, clear, buscar_processo, verificar_por_aviso, trocar_unidade, select_option, realizar_login
from flask import session
from app.config.socketio import socketio
from app.utils.exceptions import ErroRealizarLoginSei
from app.services.sistema_de_cadastro_de_processos.suap.utils import *

TARGET_PATTERNS = ['Despacho do Gabinete Nº Manual']
UNIT_SIGLA = 'SEDUC/SUAP-06631'

def abrir_arvore(driver):
    """
    Função que expande a árvore do SEI utilizando JavaScript para contornar
    problemas de visibilidade inicial do elemento.
    """
    try:
        # Garante que estamos no frame da árvore
        driver.switch_to.default_content()
        # O helper switch_to_frame deve estar definido no seu projeto
        # Caso não esteja, use: driver.switch_to.frame("ifrArvore")
        switch_to_frame(driver, (By.NAME, "ifrArvore"))

        # 2. Localiza o botão "Abrir todas as Pastas"
        # Usamos 'presence' pois o Selenium ignora elementos com width/height 0 ou ocultos por CSS no 'visibility'
        botao_expandir = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//*[@title='Abrir todas as Pastas']"))
        )

        # 3. Clique via JavaScript (Ignora restrições de visibilidade/interceptação do Selenium)
        driver.execute_script("arguments[0].click();", botao_expandir)
        
        # Pequena pausa para o DOM renderizar a expansão
        time.sleep(0.8)

    except Exception as e:
        # Log do erro para debug, mas mantém o 'pass' para não travar o processo principal
        print(f"Aviso: Não foi possível expandir a árvore automaticamente: {str(e)}")
        pass
    finally:
        # Sempre retorna ao conteúdo padrão para evitar erros em outras funções
        driver.switch_to.default_content()

def get_eventos_from_tree(driver):
    """Coleta os textos da árvore mantendo a ordem original do SEI."""
    if not _ir_para_frame_arvore(driver):
        return []
        
    # XPath focado em spans que parecem ser documentos (contêm parênteses com o ID SEI)
    xpath = "//span[contains(., '(') and contains(., ')')] | //a[contains(., '(')]"
    elements = driver.find_elements(By.XPATH, xpath)
    
    # Coletamos o texto bruto para manter a unicidade pelo ID SEI (ex: "Portaria... (75573596)")
    eventos = [el.text.strip() for el in elements if el.text.strip()]
    
    # Remove duplicatas mantendo a ordem (o último continua sendo o último)
    eventos_unicos = list(dict.fromkeys(eventos))
    
    print(f"Found {len(eventos_unicos)} unique tree elements.")
    return eventos_unicos

def _ir_para_frame_arvore(driver, timeout=10):
    """Switch to the SEI tree frame 'ifrArvore'."""
    driver.switch_to.default_content()
    try:
        WebDriverWait(driver, timeout).until(EC.frame_to_be_available_and_switch_to_it('ifrArvore'))
        print('Successfully switched to ifrArvore frame (by name)')
        return True
    except TimeoutException:
        try:
            WebDriverWait(driver, timeout).until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'ifrArvore')))
            print('Successfully switched to ifrArvore frame (by ID)')
            return True
        except TimeoutException:
            print('Failed to switch to ifrArvore frame')
            return False
    
# Relaiza o login no SEI 
def realizar_login_sei(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://sei.go.gov.br")

    time.sleep(1)

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:

        # Retorna True se o login foi realizado com sucesso
        return True

    usuario = os.getenv("usuario_SEI")
    senha = os.getenv("senha_SEI")

    # Envia o usuário
    clear(driver, (By.ID, "txtUsuario"))
    send_keys(driver, (By.ID, "txtUsuario"), usuario)

    # Envia a senha
    clear(driver, (By.ID, "pwdSenha"))
    driver.find_element(By.ID, "pwdSenha").send_keys(senha)

    # Seleciona opção 
    select_option(driver, (By.ID, "selOrgao"), "SEDUC")

    # Clica no botão de login
    click(driver, (By.ID, 'sbmAcessar'))

    # Verifica se o login foi realizado com sucesso
    WebDriverWait(driver, 5).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[@id="txtPesquisaRapida"]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Portal: Login ou senha invalidos!"]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Erro solicitando recurso Portal: Login ou senha inv?lidos"]')),))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise ErroRealizarLoginSei()
    
    # Retorna False se o login falhou
    return False

def select_processo_sei(driver, process_number):
    try:
        if not realizar_login(driver, exception=False, socket=False):
            raise Exception('Login falhou no SEI. Verifique suas credenciais.')

        # if not realizar_login_sei(driver, exception=False):
        #     raise Exception('Login falhou no SEI. Verifique suas credenciais.')
        
        verificar_por_aviso(driver)

        trocar_unidade(driver, UNIT_SIGLA)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        return process_number

    except (NoSuchElementException, TimeoutException) as e:
        logging.error(f"Error locating 'Despacho do Gabinete' in the document tree: {e}")
        return None, None, None, None, None