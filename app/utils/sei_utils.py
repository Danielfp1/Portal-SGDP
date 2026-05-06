# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import json
import time
import re

# Imports de terceiros
import os
import glob
import shutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.common import exceptions
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import *
from app.utils.exceptions import ErroAnexarDocumento, ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroLinkDocumentoSei, ErroEnviarProcessoSei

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
    send_keys(driver, (By.ID, "txtUsuario"), os.getenv("usuario_SEI"))

    # Envia a senha
    clear(driver, (By.ID, "pwdSenha"))
    driver.find_element(By.ID, "pwdSenha").send_keys(os.getenv("senha_SEI"))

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

def realizar_login_with_credentials(driver: webdriver, usuario: str, senha: str, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema SEI com credenciais passadas.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (string): Usuario que será utilizado na autenticação
        senha (string): Senha que será usada na autenticação
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://sei.go.gov.br")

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

def buscar_processo(driver: webdriver, processo: str,  exception: bool = True):
    """
    Faz a busca de um processo no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        processo (str): Número do processo a ser utilizado na busca.
        exception (bool): Se True, lança exceção em caso de erro.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Retorna um booleano dizendo se está em um iframe
    dentro_do_frame = driver.execute_script("return window.self !== window.top;")
    
    # Verifica se está dentro do Iframe esteja volta para o conteúdo padrão
    if dentro_do_frame:
        driver.switch_to.default_content()

    time.sleep(1)

    # Preenhe o input com o processo e realiza a pesquisa
    WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.ID, "txtPesquisaRapida")))
    send_keys(driver, (By.ID, "txtPesquisaRapida"), processo)
    click(driver, (By.XPATH, '//*[@id="spnInfraUnidade"]/img'))

    time.sleep(2)

    # Aguarda  o carregamento do elemento
    WebDriverWait(driver, 10).until(EC.frame_to_be_available_and_switch_to_it((By.ID, "ifrConteudoVisualizacao")))
    driver.switch_to.default_content()

    # Verifica se a busca pelo processo deu certo
    if len(driver.find_elements(By.ID, "ifrConteudoVisualizacao")) == 1:
        return True

    # Se o login falhou, lança exceção
    if exception:
        raise ErroBuscarProcessoSei()
    
    # Retorna False se o login falhou
    return False

def trocar_unidade(driver: webdriver, unidade: str, exception: bool = True):
    """
    Faz a busca de um processo no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        processo (str): Número do processo a ser utilizado na busca.
        exception (bool): Se True, lança exceção em caso de erro.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()

    # Checa se já está na unidade desejada
    unidadeElement = driver.find_element(By.ID, "lnkInfraUnidade")
    if unidadeElement.get_attribute("textContent") == unidade:
        click(driver, (By.XPATH, f"//*[text()='Controle de Processos']"))
        return True

    # Clica em unidades
    click(driver, (By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[2]/div/a"))

    # Seleciona a unidade desejada
    click(driver, (By.XPATH, f"//*[contains(text(), '{unidade}')]"))

    # Verifica se a troca foi bem sucedida
    while True:
        try:
            time.sleep(2)
            if driver.find_element(By.ID, "lnkInfraUnidade").get_attribute("textContent") == unidade:
                return True
            else:
                
                # Retorna um erro ou booleano de acordo com o parâmetro exception
                if exception:
                    raise ErroTrocarUnidadeSei()
                else:
                    return False
            
        except StaleElementReferenceException:
            pass
        
        except:
            raise


def reabrir_processo(driver: webdriver, exception: bool = True):
    """
    Reabre o processo.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.

    Returns:
        bool: Indica se a reabertura foi realizado com sucesso.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    driver.switch_to.frame("ifrVisualizacao")

    # Tenta reabrir o processo
    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
        click(driver,(By.CSS_SELECTOR, "[title='Reabrir Processo']"))

    # Verifica se a reabertura foi bem sucedida
    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Incluir Documento']")) == 1:
        return True

    # Se a troca de unidade falhou, lança exceção
    if exception:
        raise ErroReabrirProcessoSei()
    
    # Retorna False se o a troca de unidade falhou
    return False


def incluir_documento(driver: webdriver,  tipoDoc: str,  acesso: str, nivelSigilo: str = None, hipoteseLegal: str = None, modeloDoc: str = None, textoPadrao: str = None, nomeDoc: str = None, exception: bool = True):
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

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    try:
        
        # Entra no frame certo
        driver.switch_to.default_content()
        driver.switch_to.frame("ifrConteudoVisualizacao")

        # Clica em incluir documento
        click(driver, (By.CSS_SELECTOR, "[title='Incluir Documento']"))

        # Muda para o frame correto
        driver.switch_to.frame("ifrVisualizacao")
        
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

            WebDriverWait(driver, 10).until( EC.visibility_of_element_located((By.XPATH, "//*[@id='divInfraAjaxtxtTextoPadrao']")))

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

        while len(driver.window_handles) == 1:
            time.sleep(1)   

        switch_to_window(driver, -1)
        
        # Retorna o número do documento
        numero_documento = driver.title.split(" - ")[1]
        return numero_documento
    
    except Exception as e:

        # Se a inclusão do documento falhou, lança exceção
        if exception:
            raise ErroIncluirDocumentoSei()
        
        # Retorna False se a inclusão do documento falhou
        return None


def alterar_documento(driver: webdriver, html: str, html_data: str = None):
    """
    Altera um documento no processo desejado.

    Args:
        driver (WebDriver): Instância do WebDriver.
        html (str): O html do documento a ser alterado.
        html_data (str): Se enviado, altera a data do documento.
    """

    # Muda para a janela do documento (Assume que a janela do documento já está aberta e é a última janela aberta)
    driver.switch_to.window(driver.window_handles[-1])
    driver.switch_to.default_content()

    # Evita erro de caractere inválido
    html = json.dumps(html)

    # Altera o corpo do documento
    iframe = driver.find_element(By.CSS_SELECTOR, "[title='Corpo do Texto']")
    driver.switch_to.frame(iframe)
    driver.execute_script(f"document.body.innerHTML = {html};")

    # Altera a data automática
    if html_data:
        driver.switch_to.default_content()
        iframe = driver.find_element(By.CSS_SELECTOR, "[title='Data']")
        driver.switch_to.frame(iframe)
        driver.execute_script(f"document.body.innerHTML = '{html_data}';")

    # Espera necessária para salvar corretamente após qualquer alteração
    time.sleep(2)


def verificar_por_aviso(driver: webdriver, fechar_aviso: bool = True):
    """
    Verifica se há um aviso na tela e fecha o aviso.

    Args:
        driver (WebDriver): Instância do WebDriver.
    """

    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Fechar janela (ESC)']")) != 0:
        if fechar_aviso:
            switch_to_frame(driver, (By.NAME, "modal-frame"))
            click_on_invisible_element(driver, (By.NAME, "chkNovidade"))
            driver.switch_to.default_content()
            click(driver, (By.CSS_SELECTOR, "[title='Fechar janela (ESC)']"))
        return True
    
    return False


def salvar_documento(driver: webdriver):
    """
    Salva a edição de um documento.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        bool: Indica se o documento foi salvo com sucesso.
    """

    # Muda para a janela do documento (Assume que a janela do documento já está aberta e é a última janela aberta)
    driver.switch_to.window(driver.window_handles[-1])
    driver.switch_to.default_content()

    # Salva com o evento onclick do botão salvar
    while not driver.find_element(By.CSS_SELECTOR, "[data-cke-tooltip-text='Salvar (Ctrl+Alt+S)']").get_attribute("aria-disabled") == "true":

        # Simula o atalho para salvar 
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL).key_down(Keys.ALT).send_keys("s").key_up(Keys.CONTROL).key_up(Keys.ALT).perform()

        # Verifica carregamento pelo spinner
        # while driver.find_element(By.ID, "imgInfraAviso").is_displayed():
        #     time.sleep(1)

        # Aguarda mais um tempo para garantir que o documento foi salvo
        time.sleep(1)


def assinar_documento(driver, cargo, usuario, senha):
    """
    Assina um documento no SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        bool: Indica se o documento foi salvo com sucesso.
    """

    # Abre a janela de assinatura
    if len(driver.window_handles) > 1:

        
        driver.switch_to.window(driver.window_handles[-1])
        driver.switch_to.default_content()
        driver.execute_script("CKEDITOR.tools.callFunction(229,this);return false;")
    
    else:

        driver.switch_to.window(driver.window_handles[0])
        driver.switch_to.default_content()
        driver.switch_to.frame("ifrConteudoVisualizacao")
        click(driver, (By.CSS_SELECTOR, "[title='Assinar Documento']"))

    # Muda para o frame do modal
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "modal-frame"))

    # Envia caractere qualquer para verificação do recarregamento do modal
    driver.find_element(By.ID, "pwdSenha").send_keys('a')

    # Busca o usuário
    send_keys(driver, (By.ID, "txtUsuario"), usuario)
    while not driver.find_element(By.CLASS_NAME, 'infraAjaxAutoCompletar').is_displayed():
        time.sleep(0.1)
    driver.find_element(By.ID, "txtUsuario").send_keys(Keys.DOWN)
    driver.find_element(By.ID, "txtUsuario").send_keys(Keys.ENTER)

    # Aguarda o recarregamento do modal
    try:

        while driver.find_element(By.ID, "pwdSenha").get_attribute("value") != '':
            time.sleep(0.1)

    except Exception:

        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "modal-frame"))

    # Termina de preencher o modal e clica em assinar
    select_option(driver, (By.ID, "selCargoFuncao"), cargo)
    driver.find_element(By.ID, "pwdSenha").send_keys(senha)
    driver.execute_script("assinarSenha();")
    time.sleep(5)
    driver.switch_to.window(driver.window_handles[0])


def anexar_pdf(driver: webdriver, caminho_documento: str, tipo_documento: str = None, nome_na_arvore: str = None):
    """
    Anexa um documento PDF no SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        caminho_documento (str): Caminho do documento a ser anexado.
        tipo_documento (str): Tipo do documento a ser anexado.

    Returns:
        str: Número do documento anexado.
    """
    try:
        # Entra no frame certo
        driver.switch_to.default_content()
        driver.switch_to.frame("ifrConteudoVisualizacao")

        # Seleciona incluir documento
        click(driver, (By.CSS_SELECTOR, "[title='Incluir Documento']"))
        driver.switch_to.frame("ifrVisualizacao")
        if len(driver.find_elements(By.XPATH, "//*[text()=' Externo']")) == 0:
            driver.switch_to.default_content()
            driver.switch_to.frame("ifrConteudoVisualizacao")
            click(driver, (By.CSS_SELECTOR, "[title='Incluir Documento']"))
            driver.switch_to.frame("ifrVisualizacao")
        click(driver, (By.XPATH, "//*[text()=' Externo']"))

        # Preenche os campos
        select_option(driver, (By.ID, "selSerie"), option_text=tipo_documento)
        send_keys(driver, (By.ID, "txtDataElaboracao"), datetime.now().strftime("%d/%m/%Y"))
        while driver.find_element(By.ID, "txtDataElaboracao").get_attribute("value") != '': # Aguarda recarregamento da página que limpa o campo
            time.sleep(1)
        send_keys(driver, (By.ID, "txtDataElaboracao"), datetime.now().strftime("%d/%m/%Y"))
        
        if nome_na_arvore: send_keys(driver, (By.ID, "txtNomeArvore"), nome_na_arvore) # Preenche o nome do documento na arvore caso seja fornecido
        
        click(driver, (By.ID, "divOptNato"))
        click(driver, (By.ID, "divOptPublico"))
        driver.find_element(By.ID, "filArquivo").send_keys(caminho_documento)
        click(driver, (By.ID, "btnSalvar"))

        # Aguarda o documento carregar
        # while len(driver.window_handles) == 1:
        time.sleep(3)

        # Retorna o número do documento
        driver.switch_to.default_content()
        driver.switch_to.frame("ifrArvore")
        return driver.find_element(By.CLASS_NAME, "infraArvoreNoSelecionado").text.split('(')[1].split(')')[0]
    
    except Exception as e:
        raise ErroAnexarDocumento()

def enviar_email(driver: webdriver, email: str, assunto: str, mensagem: str, anexos: str = None):
    """
    Envia um e-mail pelo SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        email (str): E-mail do destinatário.
        assunto (str): Assunto do e-mail.
        mensagem (str): Corpo do e-mail.
        anexos (list): Lista de número dos documentos a serem anexados.

    Returns:
        str: Número do documento enviado
    """

    for i in range(5):

        # Vai para a página inicial do processo para evitar conflitos
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.ID, "ifrArvore"))
        click(driver, (By.XPATH, "/html/body/div[1]/div/a[2]"))

        # Entra no frame certo
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.ID, "ifrVisualizacao"))

        # Clica no ícone de email
        if click(driver, (By.CSS_SELECTOR, "[title='Enviar Correspondência Eletrônica']"), exception=False, retries=1):
            break

    # Muda para a página do e-mail
    driver.switch_to.window(driver.window_handles[-1])

    # Seleciona o destinatário
    send_keys(driver, (By.ID, "s2id_autogen1"), email)
    while driver.find_element(By.CLASS_NAME, "select2-hidden-accessible").text == '0 results are available, use up and down arrow keys to navigate.':
        time.sleep(0.1)
    while driver.find_element(By.CLASS_NAME, "select2-hidden-accessible").text != '0 results are available, use up and down arrow keys to navigate.':
        driver.find_element(By.ID, "s2id_autogen1").send_keys(Keys.ENTER)

    # Insere o assunto e a mensagem
    send_keys(driver, (By.ID, "txtAssunto"), assunto)
    send_keys(driver, (By.ID, "txaMensagem"), mensagem)

    # Insere os anexos, se houver
    if anexos:
        click(driver, (By.ID, "imgLupaDocumentos"))
        switch_to_frame(driver, (By.NAME, "modal-frame"))
        send_keys(driver, (By.ID, "txtProtocolo"), anexos)
        click(driver, (By.ID, "btnPesquisar"))
        click(driver, (By.CSS_SELECTOR, "[title='Selecionar Tudo']"))
        click(driver, (By.ID, "btnTransportarSelecao"))
        driver.switch_to.default_content()
        click(driver, (By.CSS_SELECTOR, "[title='Fechar janela (ESC)']"))

    # Clica em enviar
    driver.execute_script("submeterFormulario();")
    while not alert_is_present(driver):
        time.sleep(1)
    driver.switch_to.alert.accept()

    # Aguarda o envio do e-mail
    while len(driver.window_handles) != 1:
        time.sleep(1)

    # Retorna o número do documento
    driver.switch_to.window(driver.window_handles[0])
    driver.switch_to.default_content()
    driver.switch_to.frame("ifrArvore")
    nome_doc = driver.find_element(By.XPATH, "//span[contains(text(), 'E-mail')]").text
    return nome_doc.split(" ")[1]


def concluir_processo(driver: webdriver, flag_buscar_processo: bool = False, unidade: str = None, processo: str = None):
    """
    Conclui um processo no SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        unidade (str): Unidade do processo.
        processo (str): Número do processo.
    """

    # Busca o processo, se necessário
    if flag_buscar_processo:
        trocar_unidade(driver, unidade)
        buscar_processo(driver, processo)

    # Entra no frame certo
    driver.switch_to.default_content()
    driver.switch_to.frame("ifrVisualizacao")

    # Conclui o processo
    click(driver, (By.CSS_SELECTOR, "[title='Concluir Processo']"))


def verificar_se_processo_esta_aberto(driver: webdriver, flag_buscar_processo: bool = False, unidade: str = None, processo: str = None):
    """
    Verifica se um processo está aberto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        unidade (str): Unidade do processo.
        processo (str): Número do processo.

    Returns:
        list: Lista com as unidades em que o processo está aberto.
    """

    # Busca o processo, se necessário
    if flag_buscar_processo:
        trocar_unidade(driver, unidade)
        buscar_processo(driver, processo)

    # Entra na página inicial do processo
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrArvore"))
    driver.find_element(By.XPATH, "/html/body/div[1]/div/a[2]").click()

    # Verifica em quais unidades o processo está aberto
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrVisualizacao"))
    unidades = [a.text for a in driver.find_element(By.ID, "divArvoreInformacao").find_elements(By.TAG_NAME, "a")]

    return unidades


def link_documento(driver: webdriver, numero_evento: str = "", nome_documento: str = "", exception: bool = True):
    """
    Busca na arvore o link do documento referenciado utilizando o texto em exibição.

    Args:
        driver (WebDriver): Instância do WebDriver.
        numero_evento (str): Parte do nome do documento aprarente na arvore
        nome_documento (str): Nome do documento que consta na árvore e será utilizado para busca. <opcional>
        exception (bool): Se True, lança exceção em caso de erro.

    Returns:
        bool: Indica se o documento foi salvo com sucesso.
    """

    try:
        # Retorna um booleano dizendo se está em um iframe
        dentro_do_frame = driver.execute_script("return window.self !== window.top;")
        
        # Verifica se está dentro do Iframe esteja volta para o conteúdo padrão
        if dentro_do_frame:
            driver.switch_to.default_content()

        # Muda para o frame desejado
        driver.switch_to.frame("ifrArvore")

        if numero_evento:
            # Busca o elemento na arvore
            id = driver.find_element(By.XPATH, f"//span[contains(text(), '{numero_evento}')]").get_attribute("id")
        else:
            # Busca o elemento na arvore
            id = driver.find_element(By.XPATH, f"//span[contains(text(), '{nome_documento}')]").get_attribute("id")

        # Separa o número do texto
        id_sei = re.search(r'\d+', id).group()

        # Volta para o frame padrão 
        driver.switch_to.default_content()

        # Devolve o id do documento
        return id_sei 
    
    except NoSuchElementException:

        try:
            # Script para percorrer a página buscando as pastas fechadas no processo
            driver.execute_script("""
                
                var divsOcultas = document.querySelectorAll('div.infraArvore[style*="display: none"]');
                
                
                // Itera e abre cada pasta
                Array.from(divsOcultas).forEach(function(div) {
                    try {
                        // Extrai o número da pasta do ID
                        var numeroPasta = div.id.replace('divPASTA', '');
                        
                        // Chama a função de abertura
                        if (numeroPasta && typeof abrirFecharPasta === 'function') {
                            abrirFecharPasta('PASTA' + numeroPasta);
                        }
                        
                    } catch(e) {
                        console.error('Erro ao abrir pasta', numeroPasta, e);
                    }
                });
                
                // Força um reflow para garantir renderização
                document.body.clientWidth;
            """)
            # Busca o elemento novamente na arvore
            if numero_evento:
                id = driver.find_element(By.XPATH, f"//span[contains(text(), '{numero_evento}')]").get_attribute("id")
            else:
                id = driver.find_element(By.XPATH, f"//span[contains(text(), '{nome_documento}')]").get_attribute("id")

            # Separa o número do texto
            id_sei = re.search(r'\d+', id).group()

            # Volta para o frame padrão 
            driver.switch_to.default_content()

            # Devolve o id do documento
            return id_sei 
        except NoSuchElementException:
            pass
        
        # Se a busca do documento falhou, lança exceção
        if exception:
            raise ErroLinkDocumentoSei("Verifique o número do Evento Requerimento, não foi possível encontrar na arvore do processo.")
    
        # Retorna False se o a troca de unidade falhou
        return False
    
    except Exception as e:

         # Se a busca do documento falhou, lança exceção
        if exception:
            raise ErroLinkDocumentoSei()
        
        # Retorna False se o a troca de unidade falhou
        return False

def enviar_processo(driver: webdriver, unidades: list, manter_processo_aberto: bool = False, exception: bool = True):
    """
    Envia um processo no SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        unidades (list): Lista das unidades para enviar o processo.

    Returns:
        bool: Indica se o processo foi enviado foi salvo com sucesso.
    """

    # Abre a janela de assinatura
    driver.switch_to.window(driver.window_handles[0])
    driver.switch_to.default_content()
    driver.switch_to.frame("ifrConteudoVisualizacao")
    try:
        click(driver, (By.CSS_SELECTOR, "[title='Enviar Processo']"))
        
        driver.switch_to.frame("ifrVisualizacao")
        
        for unidade in unidades:
            # Digita código da unidade
            send_keys(driver, (By.ID, "txtUnidade"), unidade, check_value=False)
            # Aguarda busca do código
            WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.XPATH, "//*[@id='divInfraAjaxtxtUnidade']/ul/li/a")))
            # Seleciona unidade
            driver.find_element(By.XPATH, "//*[@id='divInfraAjaxtxtUnidade']/ul/li/a").click()
            time.sleep(.5)
        if manter_processo_aberto:
            # Mantém o processo aberto
            click(driver, (By.CSS_SELECTOR, "label[for='chkSinManterAberto']"))
        # Envia o processo
        driver.find_element(By.NAME, "sbmEnviar").click()
    except Exception as e:
        # Se o envio do processo falhou, lança exceção
        if exception:
            raise ErroEnviarProcessoSei()
        
        # Retorna False se o envio do processo falhou
        return None
    
def salvar_documento_pdf(driver: webdriver, documento, caminho):
    """
    Salva o documento em um diretório local
    
    Args:
        driver (WebDriver): Instância do WebDriver.
        identificador (string): String que irá identificar qual documento salvar.
        diretorio (string): Diretório onde será salvo o documento desejado

    Returns:
        bool: Indica se o processo foi enviado foi salvo com sucesso.
    """ 
    # Chama a função para abrir a arvore caso necessário
    abrir_arvore(driver)

    driver.switch_to.default_content()
    driver.switch_to.frame("ifrArvore")
    driver.execute_script("document.body.style.zoom='50%'")

    # Seleciona o documento desejado
    click(driver, (By.XPATH, f"//a[.//span[contains(text(), '{documento}')]]"))
    driver.switch_to.default_content()
    driver.switch_to.frame("ifrConteudoVisualizacao")

    # Seleciona a opção do menu
    click(driver, (By.CSS_SELECTOR, "[title='Gerar Arquivo PDF do Documento']"))
    driver.switch_to.frame("ifrVisualizacao")

    # Clica em gerar
    click(driver, (By.XPATH, "//*[@id='divInfraBarraComandosSuperior']/button[1]"))
    time.sleep(5)

    # Caminho da pasta de downloads
    downloads_path = os.path.expanduser("~/Downloads")

    # Pegando todos os arquivos da pasta
    arquivos = glob.glob(os.path.join(downloads_path, "*"))

    # Verifica se há arquivos
    if not arquivos:
        print("Nenhum arquivo encontrado na pasta de Downloads.")
    else:
        # Pega o arquivo mais recente
        ultimo_arquivo = max(arquivos, key=os.path.getctime)

        # Caminho de destino
        destino = os.path.expanduser(caminho)  # Mude o nome e extensão

        # Move e renomeia
        shutil.move(ultimo_arquivo, destino)

def send_keys_negrito(elemento, texto):
    """
    Digita no documento o texto em negrito
    
    Args:
        elemento (WebDriver): Instância do WebDriver.
        texto (string): Texto que será digitado
    """ 
    # Habilita o negrito
    elemento.send_keys(Keys.CONTROL, "b")
    
    # Encaminha o texto em negrito
    elemento.send_keys(texto)

    # Desabilita  o negrito
    elemento.send_keys(Keys.CONTROL, "b")

def inserir_link_documento(driver: webdriver, elemento, evento):
    """
    Coloca um link de uma evento SEI no documento em edição
    
    Args:
        elemento (WebDriver): Instância do elemento.
        evento (string): Texto que será digitado
    """ 
    # Digita o numero do evento 
    elemento.send_keys(evento)

    # Cria um objeto com a instancia do driver
    actions = ActionChains(driver)

    # Pressiona e mantem pressionado
    actions.key_down(Keys.SHIFT)
    
    for i in range(len(evento)):
        # Aperta a seta pra esquerda do tamanho da palavra
        actions.send_keys(Keys.ARROW_LEFT)

    # Solta o botão pressionado
    actions.key_up(Keys.SHIFT)
    actions.perform() # Executa os comandos

    # Atalho para inserir link
    elemento.send_keys(Keys.CONTROL, "k")

    # Insere o link e volta para o documento
    actions.send_keys(evento).send_keys(Keys.ENTER).send_keys(Keys.ARROW_RIGHT).pause(1).send_keys(Keys.ARROW_RIGHT).perform()

def inserir_evento_sei(driver: webdriver, evento):
    """
    COloca um link de uma evento SEI no documento em edição
    
    Args:
        elemento (WebDriver): Instância do elemento.
        evento (string): N° Evento que será referênciado
    """ 
    # Cria um objeto com a instancia do driver
    actions = ActionChains(driver)

    # Pressiona e mantem pressionado
    actions.key_down(Keys.SHIFT).key_down(Keys.CONTROL).send_keys("l").key_up(Keys.SHIFT).key_up(Keys.CONTROL).perform()

    # Insere o evento passado e volta para o documento
    actions.send_keys(evento).send_keys(Keys.ENTER).pause(1).perform()

def substituir(driver, valor_original: str, novo_valor: str):
    """
    Utiliza a função encontrar e substituir do novo editor de texto do SEI.

    Params:
        driver: Driver do navegador.
        valor_original: valor a ser substituído.
        novo_valor: valor que substituirá o valor original.
    """

    # Abre a janela de substituição
    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']"))
    element.send_keys(Keys.CONTROL, "f")
    time.sleep(0.5)

    # Localiza o valor original
    campos_input = WebDriverWait(driver, 10).until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "input.ck-input-text")))
    campos_input[0].send_keys(valor_original)
    time.sleep(0.5)

    click(driver, (By.XPATH, "//button[contains(@class,'ck-button-find')]//span[text()='Localizar']"))
    time.sleep(0.5)

    # Substitui o valor
    campos_input[1].send_keys(Keys.CONTROL, "a")
    campos_input[1].send_keys(Keys.BACK_SPACE)
    campos_input[1].send_keys(novo_valor)
    time.sleep(0.5)

    click(driver, (By.XPATH, "//*[text()='Substituir']"))
    time.sleep(0.5)

def substituir_todos(driver, valor_original: str, novo_valor: str):
    """
    Utiliza a função encontrar e substituir do novo editor de texto do SEI.

    Params:
        driver: Driver do navegador.
        valor_original: valor a ser substituído.
        novo_valor: valor que substituirá o valor original.
    """

    # Abre a janela de substituição
    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']"))
    element.send_keys(Keys.CONTROL, "f")
    time.sleep(0.5)

    # Localiza o valor original
    campos_input = WebDriverWait(driver, 10).until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "input.ck-input-text")))
    campos_input[0].send_keys(valor_original)
    time.sleep(0.5)

    click(driver, (By.XPATH, "//button[contains(@class,'ck-button-find')]//span[text()='Localizar']"))
    time.sleep(0.5)

    # Substitui o valor
    campos_input[1].send_keys(Keys.CONTROL, "a")
    campos_input[1].send_keys(Keys.BACK_SPACE)
    campos_input[1].send_keys(novo_valor)
    time.sleep(0.5)

    click(driver, (By.XPATH, "//*[text()='Substituir todos']"))
    time.sleep(0.5)


def get_unidades_usuario(driver: webdriver) -> list:
    """
    Busca as unidades habilitadas do usuário logado.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list: Lista com as unidades do usuário.
    """

    # Muda para o frame padrão
    driver.switch_to.default_content()

    # Acessa a página de unidades
    click(driver, (By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[2]/div/a"))

    # Percorre a tabela de unidades
    table_unidades = get_table_data(driver, (By.XPATH, "//*[@id='divInfraAreaTabela']/table/tbody"))
    unidades = []
    for row in table_unidades[1:]:
        unidades.append({
            "sigla": row[1],
            "nome": row[2],
            "orgao": row[3],
        })
    
    # Retorna a lista de unidades
    return unidades


def buscar_processos_abertos_unidade(driver: webdriver, unidade: str):
    """Busca processos abertos na unidade especificada."""

    # Verifica se a unidade atual é a desejada
    while not trocar_unidade(driver, unidade, exception=False):
        time.sleep(1)

    # # Abre a visualização detalhada e marca todos os detalhes
    if remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[text()='Visualização detalhada']"):
        click(driver, (By.XPATH, "//*[text()='Visualização detalhada']"))
    
    # Habilita todos os detalhes
    click(driver, (By.XPATH, "//*[text()='Configurar detalhe']"))
    switch_to_frame(driver, (By.NAME, "modal-frame"))
    inputs = driver.find_elements(By.TAG_NAME, 'input')
    for input_element in inputs:
        if input_element.get_attribute('type') == 'checkbox' and not input_element.is_selected():
            click(driver, (By.XPATH, f"//label[@for='{input_element.get_attribute('id')}']")) # Clica no label visto que o input está escondido

    # Salva e volta para a página principal
    click(driver, (By.NAME, 'sbmSalvar'))
    driver.switch_to.default_content()

    # Busca os processos da página
    processos = []
    while True:

        # Espera a tabela carregar
        time.sleep(2)

        # Extrai os dados da tabela
        while True:
            try:
                processos_pagina = driver.execute_script("""
                    // Encontra a tabela
                    const tbody = arguments[0];
                    const rows = tbody.rows;
                    const processos = [];

                    // Itera sobre as linhas, começando da segunda (índice 1) para pular o cabeçalho
                    for (let i = 1; i < rows.length; i++) {
                        const cells = rows[i].cells;
                        processos.push({
                            "processo": cells[2].innerText,
                            "atribuicao": cells[3].innerText,
                            "anotacao": cells[4].innerText,
                            "tipo": cells[5].innerText,
                            "especificacao": cells[6].innerText,
                            "prioridade": cells[7].innerText,
                            "interessados": cells[8].innerText,
                            "observacao": cells[9].innerText,
                            "controle_de_prazo": cells[10].innerText,
                            "para_devolver": cells[11].innerText,
                            "aguardando_retorno": cells[12].innerText,
                            "ultima_movimentacao": cells[13].innerText,
                            "marcadores": cells[14].innerText,
                        });
                    }
                    return processos;
                """, driver.find_element(By.XPATH, '//*[@id="tblProcessosDetalhado"]/tbody'))
                break
            except exceptions.StaleElementReferenceException:
                time.sleep(1)
        processos.extend(processos_pagina)

        # Verifica se existe a próxima página
        if not driver.find_elements(By.XPATH, "//*[@title='Próxima Página']"):
            break
        
        try:
            click(driver, (By.XPATH, "//*[@title='Próxima Página']"))
        except exceptions.NoSuchElementException:
            break

    return processos

def abrir_arvore(driver: webdriver):
    """
    Função que extende a arvore sempre que estiver recolhida
    """
    try:
        # Muda o frame para o da arvore
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "ifrArvore"))
        
        element = WebDriverWait(driver, 5).until(
            EC.visibility_of_element_located((By.XPATH, "//*[@title='Abrir todas as Pastas']"))
            )

        click(driver, (By.XPATH, "//*[@title='Abrir todas as Pastas']"))

    except:
        pass