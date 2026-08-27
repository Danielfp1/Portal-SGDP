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
from app.utils.sei_utils import click, send_keys, clear, buscar_processo, verificar_por_aviso, trocar_unidade, select_option
from flask import session
from app.config.socketio import socketio
from app.utils.exceptions import ErroRealizarLoginSei
from app.services.sistema_de_cadastro_de_processos.suap.utils import *
from app.utils.sei_utils import realizar_login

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

def normalize_text(text):
    if text is None:
        return ''
    text = str(text).strip().lower()
    text = re.sub(r'\s+', ' ', text)
    return text

def encontrar_evento(eventos):
    """Busca o evento, começando pelo final da árvore (mais recente)."""
    print(f"Searching for the latest target event among {len(eventos)} items...")
    
    # O segredo está no reversed(): ele começa a busca pelo último documento da árvore
    for text in reversed(eventos):
        norm_text = normalize_text(text)
        
        # 1. Busca por padrões exatos (Prioridade)
        for pattern in TARGET_PATTERNS:
            if normalize_text(pattern) in norm_text:
                print(f"Latest pattern match found: {text}")
                return text
                
    print("No matching event found.")
    return None

def _extrair_numero_parenteses(texto):
    match = re.search(r'\((\d+)\)', texto)
    if match:
        return match.group(1)
    print(f"No number in parentheses in '{texto}'")
    return None

def _clicar_evento_na_arvore(driver, target_text):
    _ir_para_frame_arvore(driver)

    # Secondary fallback: a containing matching span
    xpath_a = f"//a[.//span[contains(normalize-space(.), '{target_text}')]]"
    try:
        a = driver.find_element(By.XPATH, xpath_a)
        driver.execute_script("arguments[0].click();", a)
        print("Clicked <a> containing matching span via JS")
        return
    except NoSuchElementException:
        print(f"Could not locate event with key '{target_text}'")
        raise
    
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
    WebDriverWait(driver, 15).until(EC.any_of(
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

def remove_marker_and_save(driver, process_number):
    """Remove marker and save the document"""
    try:
        # Switch to the default content before accessing frames
        driver.switch_to.default_content()
        time.sleep(1)

        # Step 1: Access the Tree iFrame and Click on Process Link by process number
        tree_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrArvore"]'))
        )
        driver.switch_to.frame(tree_iframe)
        time.sleep(1)

        # Locate the process link by matching the process number in the span element
        process_number_xpath = f'//span[@class="noVisitado" and text()="{process_number}"]'
        process_number_element = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, process_number_xpath))
        )
        time.sleep(1)

        # Scroll the element into view
        driver.execute_script("arguments[0].scrollIntoView(true);", process_number_element)
        time.sleep(1)

        # Click on the process link (span element containing the process number)
        process_number_element.click()
        time.sleep(1)

        # Step 2: Switch to Parent iFrame
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)
        time.sleep(1)

        # Step 3: Click on the Marker Icon by its src attribute
        marker_icon = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//img[contains(@src, "marcador_gerenciar.svg")]'))
        )
        marker_icon.click()
        time.sleep(1)

        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)
        time.sleep(1)

        # Step 4: Locate and Click the White Marker Checkbox
        white_marker_checkbox = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="tblMarcadores"]/tbody/tr[2]/td[1]/div'))
        )
        white_marker_checkbox.click()
        time.sleep(1)

        # Step 5: Click the "Remove" Button
        remove_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="btnRemover"]'))
        )
        remove_button.click()
        time.sleep(1)

        # Step 6: Handle the Alert
        WebDriverWait(driver, 10).until(EC.alert_is_present())
        alert = driver.switch_to.alert
        alert.accept()
        time.sleep(1)
        logging.info("White marker successfully removed and document saved.")
    except Exception as e:
        logging.error(f"An error occurred in remove_marker_and_save: {e}")

def add_marker_and_save(driver, process_number):
    """Add marker and save the document"""
    try:
        # Click the "Add" button
        add_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="btnAdicionar"]'))
        )
        add_button.click()
        time.sleep(1)
        # Click the dropdown menu and select the "RETIFICAÇÃO - APOSTILAMENTO" option
        dropdown_menu = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="selMarcador"]/div/a'))
        )
        dropdown_menu.click()
        time.sleep(1)
        option_to_select = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//li[normalize-space()='RETIFICAÇÃO - APOSTILAMENTO']"))
        )
        option_to_select.click()
        time.sleep(1)
        # Click the save button
        save_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="sbmSalvar"]'))
        )
        save_button.click()
        time.sleep(1)
        # Confirm that the marker was added
        WebDriverWait(driver, 30).until(
            EC.text_to_be_present_in_element((By.XPATH, '/html/body/div[1]/div/div/form/div[3]/table/tbody/tr[2]/td[2]'), "RETIFICAÇÃO - APOSTILAMENTO")
        )
        logging.info("Marker successfully saved as 'RETIFICAÇÃO - APOSTILAMENTO'.")
    except TimeoutException:
        logging.error("Timeout while adding the marker - it may not have been saved.")
        return False
    except Exception as e:
        logging.error(f"Error occurred while adding the marker: {e}")
        return False
    finally:
        pass

def bold_selected_words(text):
    """Bold selected words in the text"""
    words_to_bold = {"VENCIMENTO", 
                "GRATIFICAÇÃO ADICIONAL", 
                "GRATIFICAÇÃO DE INCENTIVO FUNCIONAL", 
                "GRATIFICAÇÃO DE FORMAÇÃO AVANÇADA",
                "COMPLEMENTAÇÃO DO SALÁRIO MÍNIMO",
                "GRATIFICAÇÃO DE CAPACITAÇÃO CONTINUADA",
                "VENCIMENTO EFETIVO"
                }
    for word in words_to_bold:
        text = re.sub(rf'\b{word}\b', f'**{word}**', text)
    return text

def extract_data_from_sei(driver, process_number):
    try:
        if not realizar_login(driver, exception=False, socket=False):
            raise Exception('Login falhou no SEI. Verifique suas credenciais.')
        
        # if not realizar_login_sei(driver, exception=False, socket=False):
            # raise Exception('Login falhou no SEI. Verifique suas credenciais.')
        
        verificar_por_aviso(driver)

        trocar_unidade(driver, UNIT_SIGLA)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        # return driver, process_number

        eventos = get_eventos_from_tree(driver)

        evento = encontrar_evento(eventos)

        evento_despacho = _extrair_numero_parenteses(evento)

        _clicar_evento_na_arvore(driver, evento_despacho)

        time.sleep(2)

        # Switch to document content frames (following the working pattern)
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)

        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)

        document_body = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '/html/body'))
        )
        document_text = document_body.text

        if "resolvem retificar" in document_text.lower():
            logging.info("Phrase 'resolvem retificar' found.")
            remove_marker_and_save(driver, process_number)
            add_marker_and_save(driver, process_number)            
            return evento_despacho, None, None, None, None
        
        despacho_match = re.search(r"DESPACHO Nº\s*([\s\S]*?)\n", document_text)
        titulo_despacho = despacho_match.group(0).strip() if despacho_match else "Unknown"
        titulo_despacho = re.sub(r"^DESPACHO Nº\s*", "", titulo_despacho)
        logging.info(f"DESPACHO Nº: {titulo_despacho}")

        # portaria_pattern = r"Portaria\s+n(?:\.|[º°])?\s*(\d+,\s*de\s*\d{1,2}\s*(?:de\s*)?([A-Za-zçãÁÉÍÓÚÂÊÎÔÛÀüÜ]+)\s*de\s*\d{4})"
        # Regex atualizada: Agora aceita [Mês de Ano] OU [do mesmo mês e ano]
        portaria_pattern = r"Portaria\s+(?:n(?:\.|[º°])?\s*)?(\d+,\s*de\s*\d{1,2}\s+(?:(?:de\s+)?([A-Za-zçãÁÉÍÓÚÂÊÎÔÛÀüÜ]+)\s+de\s+\d{4}|do\s+mesmo\s+mês\s+e\s+ano))"
        portaria_match = re.search(portaria_pattern, document_text, re.IGNORECASE)

        if portaria_match:
            full_match = portaria_match.group(1).strip()
            # O group(2) só existirá se for uma data padrão (ex: fevereiro)
            month_group = portaria_match.group(2)
            
            if month_group:
                month_name = month_group.strip()
                month_name_pattern_part = re.escape(month_name)
                # Sua lógica de normalização (adicionar "de" se faltar)
                if re.search(r"\d{1,2}\s+" + month_name_pattern_part, full_match, re.IGNORECASE) and \
                    not re.search(r"\d{1,2}\s+de\s+" + month_name_pattern_part, full_match, re.IGNORECASE):
                    titulo_portaria = re.sub(r"(\d{1,2})\s+(" + month_name_pattern_part + r")", r"\1 de \2", full_match, flags=re.IGNORECASE)
                else:
                    titulo_portaria = full_match
            else:
                # Se caiu no "do mesmo mês e ano", Group 2 é None, então usamos o full_match direto
                titulo_portaria = full_match
            
            titulo_portaria = re.sub(r'\s+', ' ', titulo_portaria).strip()
            logging.info(f"PORTARIA Nº: {titulo_portaria}")
        else:
            titulo_portaria = None
            logging.warning("Portaria nº information not found in the document.")

        # 1. Regex mais flexível: 
        # [-.\s]+ permite um ou mais caracteres de separação (espaço, ponto ou traço) entre o bloco 3 e o bloco 4
        cpf_pattern = r"CPF\s*(?:n[º°.]?\s*)?:?\s*(\d{3}\.\d{3}\.\d{3}[-.\s]+\d{2})"
        cpf_match = re.search(cpf_pattern, document_text, re.IGNORECASE)

        # cpf_pattern = r"CPF n[º°]\s*:?\s*(\d{3}\.\d{3}\.\d{3}\s*[-\.]\s*\d{2})"
        # cpf_match = re.search(cpf_pattern, document_text, re.IGNORECASE)
        cpf_number = cpf_match.group(1).strip() if cpf_match else None
        if cpf_number:
            cpf_number = cpf_number.replace(" ", "")
            cpf_number = re.sub(r'(\d{3})\.(\d{3})\.(\d{3})[.\-](\d{2})', r'\1.\2.\3-\4', cpf_number)
            if not re.match(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', cpf_number):
                logging.warning(f"CPF format could not be normalized: {cpf_number}")
        if cpf_number and not re.match(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', cpf_number):
            logging.warning(f"Extracted CPF does not match expected format: {cpf_number}")
        elif not cpf_number:
            logging.error("CPF number not found in the document text.")
            return None, titulo_despacho, titulo_portaria, None, None

        # --- START OF REGEX-BASED PHRASE SEARCH ---
        start_index = cpf_match.end() if cpf_match else 0
        search_text_after_cpf = document_text[start_index:]

        patterns = [
            {'pattern': r"cálculos de proventos \(Código SEI n[º°]\s*", 'priority': 1},
            {'pattern': r"cálculos elaborados à planilha \(Código SEI n[º°]\s*", 'priority': 1},
            {'pattern': r"cálculos de proventos \(", 'priority': 2}
        ]
        
        found_matches = []
        for p in patterns:
            match = re.search(p['pattern'], search_text_after_cpf, re.IGNORECASE)
            if match:
                found_matches.append({
                    'start_pos': start_index + match.start(),
                    'priority': p['priority']
                })

        if not found_matches:
            logging.warning("No defined end phrase found after the CPF in the document text.")
            return evento_despacho, titulo_despacho, titulo_portaria, None, None

        found_matches.sort(key=lambda x: (x['start_pos'], x['priority']))
        best_match_info = found_matches[0]
        end_phrase_start_index = best_match_info['start_pos']
        search_area_for_paren = document_text[end_phrase_start_index:]
        closing_paren_offset = search_area_for_paren.find(')')
        
        if closing_paren_offset == -1:
            logging.error("Could not find a closing parenthesis ')' after the target phrase.")
            return evento_despacho, titulo_despacho, titulo_portaria, None, None
            
        definitive_end_index = end_phrase_start_index + closing_paren_offset + 1
        texto_despacho = document_text[start_index:definitive_end_index]
        texto_despacho = bold_selected_words(texto_despacho)
        text_inside_parens = search_area_for_paren[:closing_paren_offset]
        number_match = re.search(r'(\d+)', text_inside_parens)
        evento_planilha = number_match.group(1).strip() if number_match else None
        
        if not evento_planilha:
            logging.error(f"Could not extract SEI number from inside the parentheses. Content: '{text_inside_parens}'")
            return evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, None
        
        return evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, evento_planilha

    except (NoSuchElementException, TimeoutException) as e:
        logging.error(f"Error locating 'Despacho do Gabinete' in the document tree: {e}")
        return None, None, None, None, None