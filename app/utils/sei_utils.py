# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time

# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import click, send_keys, clear, select_option
from app.utils.exceptions import ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroSalvarDocumentoSei, ErroLinkDocumentoSei

# Relaiza o login no SEI 
def realizar_login(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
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

    # Envia o usuário
    clear(driver, (By.ID, "txtUsuario"))
    send_keys(driver, (By.ID, "txtUsuario"), "06343161171")

    # Envia a senha
    clear(driver, (By.ID, "pwdSenha"))
    driver.find_element(By.ID, "pwdSenha").send_keys("1072697ass")

    # Seleciona opção 
    select_option(driver, (By.ID, "selOrgao"), "SEDUC")

    # Clica no botão de login
    click(driver, (By.ID, 'Acessar'))

    # Verifica se o login foi realizado com sucesso
    WebDriverWait(driver, 5).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Erro solicitando recurso Portal: Login ou senha inv?lidos"]')),
        EC.presence_of_element_located((By.XPATH, '//*[@id="txtPesquisaRapida"]'))))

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

def buscar_processo(driver: webdriver, processo: str,  exception: bool = True, socket: bool = True):
    """
    Faz a busca de um processo no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        processo (str): Número do processo a ser utilizado na busca.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Retorna um booleano dizendo se está em um iframe
    dentro_do_frame = driver.execute_script("return window.self !== window.top;")
    
    # Verifica se está dentro do Iframe esteja volta para o conteúdo padrão
    if dentro_do_frame:
        driver.switch_to.default_content()

    # Preenhe o input com o processo e realiza a pesquisa
    send_keys(driver, (By.ID, "txtPesquisaRapida"), processo)
    click(driver, (By.XPATH, '//*[@id="spnInfraUnidade"]/img'))

    # Aguarda  o carregamento do elemento
    WebDriverWait(driver, 5).until(EC.frame_to_be_available_and_switch_to_it((By.ID, "ifrVisualizacao")))
    driver.switch_to.default_content()

    # Verifica se a busca pelo processo deu certo
    if len(driver.find_elements(By.ID, "ifrVisualizacao")) == 1:
        return True

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro na busca do processo.'})

    # Se o login falhou, lança exceção
    if exception:
        raise ErroBuscarProcessoSei()
    
    # Retorna False se o login falhou
    return False

def trocar_unidade(driver: webdriver, unidade: str, exception: bool = True, socket: bool = True):
    """
    Faz a busca de um processo no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        processo (str): Número do processo a ser utilizado na busca.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """
    # Clica em unidades
    click(driver, (By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[3]/div/a"))

    # Seleciona a unidade desejada
    click(driver, (By.XPATH, f"//*[contains(text(), '{unidade}')]"))

    # Verifica se a troca foi bem sucedida
    if driver.find_element(By.ID, "lnkInfraUnidade").get_attribute("textContent") == unidade:
        return True

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro na troca de unidade.'})

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroTrocarUnidadeSei()
    
    # Retorna False se o a troca de unidade falhou
    return False

def reabrir_processo(driver: webdriver, exception: bool = True, socket: bool = True):
    """
    Reabre o processo.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se a reabertura foi realizado com sucesso.
    """
    # Retorna um booleano dizendo se está em um iframe
    dentro_do_frame = driver.execute_script("return window.self !== window.top;")
    
    # Verifica se está dentro do Iframe caso não esteja entra no frame desejado
    if not dentro_do_frame:
        driver.switch_to.frame("ifrVisualizacao")

    # Verifica se a troca foi bem sucedida
    click(driver,(By.CSS_SELECTOR, "[title='Reabrir Processo']"))

    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Incluir Documento']")) == 1:
        return True

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro na reabertura do processo.'})

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroReabrirProcessoSei()
    
    # Retorna False se o a troca de unidade falhou
    return False


def incluir_documento(driver: webdriver,  tipoDoc: str,  acesso: str, nivelSigilo: str = None, hipoteseLegal: str = None, modeloDoc: str = None, textoPadrao: str = None, nomeDoc: str = None, exception: bool = True, socket: bool = True):
    """
    Inclui um documento no processo desejado.

    Args:
        driver (WebDriver): Instância do WebDriver.
        tipoDoc (str): O tipo de documento a ser incluído.
        acesso (str): O nível de acesso definido para o documento
        modeloDoc (str): Caso deseja reutilizar algum modelo existente. <opcional>
        textoPadrao (str): Caso deseja utilizar algum texto padrão cadastrado. <opcional>
        nomeDoc (str): nome do documento. <opcional>
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """
    # Retorna um booleano dizendo se está em um iframe
    dentro_do_frame = driver.execute_script("return window.self !== window.top;")
    
    # Verifica se está dentro do Iframe caso não estja entra no frame desejado
    if not dentro_do_frame:
        driver.switch_to.frame("ifrVisualizacao")

    # Clica em incluir documento
    click(driver, (By.CSS_SELECTOR, "[title='Incluir Documento']"))

    # Seleciona o tipo de documento
    click(driver, (By.XPATH, f"//*[text()='{tipoDoc}']"))

    if modeloDoc:
        # Clica em texto padrão
        click(driver, (By.XPATH, "//*[@id='divOptProtocoloDocumentoTextoBase']/div/label"))

        # Insere o número do documento modelo a ser utilizado
        send_keys(driver, (By.ID, "txtProtocoloDocumentoTextoBase"), modeloDoc)

    elif textoPadrao:
        # Clica em texto padrão
        click(driver, (By.XPATH, "//*[@id='divOptTextoPadrao']/div/label"))

        # Insere o nome do texto padrão a ser utilizado
        send_keys(driver, (By.ID, "txtTextoPadrao"), textoPadrao)

        WebDriverWait(driver, 10).until(
                EC.visibility_of_element_located((By.XPATH, "//*[@id='divInfraAjaxtxtTextoPadrao']"))
                )

        click(driver, (By.XPATH, "//*[@id='divInfraAjaxtxtTextoPadrao']"))

    if nomeDoc:
        send_keys(driver, (By.ID, "txtNomeArvore"), nomeDoc)

    if acesso == "Público":
        # Seleciona a opção público
        click(driver, (By.ID, "divOptPublico"))

    elif acesso == "Restrito":
        # Seleciona a opção restrito
        click(driver, (By.ID, "divOptRestrito"))

        # Seleciona a hipótese legal
        select_option(driver, (By.ID, "selHipoteseLegal"), hipoteseLegal)
    else:
        # Seleciona a opção sigiloso
        click(driver, (By.ID, "divOptSigiloso"))
        
        # Seleciona o nível de sigilo
        select_option(driver, (By.ID, "selGrauSigilo"), nivelSigilo)

        # Seleciona a hipótese legal
        select_option(driver, (By.ID, "selHipoteseLegal"), hipoteseLegal)
    
    # Clica em salvar
    click(driver, (By.ID, "btnSalvar"))

    # Aguarda um tempo para a janela abrir
    WebDriverWait(driver, 10).until(
        EC.new_window_is_opened(driver.window_handles)
    )

    # Puxa a quantidade de janelas abertas
    janelas = driver.window_handles

    # Verifica se deu certo
    if len(janelas) > 1:
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro na inclusão de documento.'})

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroIncluirDocumentoSei()
    
    # Retorna False se o a troca de unidade falhou
    return False

def salvar_documento(driver: webdriver, exception: bool = True, socket: bool = True):
    
    # Retorna um booleano dizendo se está em um iframe
    dentro_do_frame = driver.execute_script("return window.self !== window.top;")
    
    # Verifica se está dentro do Iframe caso esteja volta pro conteúdo padrão
    if dentro_do_frame:
        driver.switch_to.default_content()
    
    # Aguarda até que o botão esteja disponível para ser clicado
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "[title='Salvar (Ctrl+Alt+S)']"))
    )
    
    # Espera um momento
    time.sleep(2)

    # CLica em salvar
    click(driver, (By.CSS_SELECTOR, "[title='Salvar (Ctrl+Alt+S)']"))
    
    # Espera enquanto o spinner está presente na tela
    espera = driver.find_element(By.ID, "imgInfraAviso")
    while espera.is_displayed():
        pass

    # Busca o elemento do botão salvar
    botaoSalvar = driver.find_element(By.CSS_SELECTOR, "[title='Salvar (Ctrl+Alt+S)']")
    
    # Verifica se está desativado (significa que deu certo)
    if botaoSalvar.get_attribute("aria-disabled") == "true":
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro ao salvar documento.'})

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroSalvarDocumentoSei()
    
    # Retorna False se o a troca de unidade falhou
    return False

def link_documento(driver: webdriver, nome: str, exception: bool = True, socket: bool = True):
    
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Erro ao salvar documento.'})

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroLinkDocumentoSei()
    
    # Retorna False se o a troca de unidade falhou
    return False