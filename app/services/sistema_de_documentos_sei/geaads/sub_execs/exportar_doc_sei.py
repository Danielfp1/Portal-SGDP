import re
import os
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from app.utils.selenium_utils import switch_to_frame
from app.utils.sei_utils import click, send_keys, clear, buscar_processo, verificar_por_aviso, trocar_unidade, select_option
import time
from app.config.socketio import socketio
from app.utils.exceptions import ErroRealizarLoginSei
from app.utils.selenium_utils import click_on_invisible_element
import shutil
import unicodedata
from app.config.requests import requests_session

UNIT_SIGLA = 'SEDUC/SUPVF-12482'

def extrair_documentos_sei(driver, process_number, status, vinculo_id):
    try:
        # if not realizar_login_sei(driver, exception=False):
            # raise Exception('Login falhou no SEI. Verifique suas credenciais.')
        
        # verificar_por_aviso(driver)

        trocar_unidade(driver, UNIT_SIGLA)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        # return driver, process_number

        eventos = get_eventos_from_tree(driver)

        # =====================================================================
        # === 1. Buscar e exportar POSSE (Com dupla tentativa) ================
        # =====================================================================
        target_patterns_posse = ["Termo de Posse"]
        
        # Inicia variáveis para não quebrar o return final
        resultado_posse = None
        data_posse_sei = None
        data_nomeacao = None
        frase_nomeacao = None
        caminho_posse = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads\posse"
        
        # TENTATIVA 1: Busca o PRIMEIRO evento da lista
        evento_posse = encontrar_primeiro_evento_termo(eventos, target_patterns_posse)
        
        if evento_posse:
            evento_despacho = _extrair_numero_parenteses(evento_posse)
            evento_ativo_posse = evento_despacho  # Guarda qual evento está selecionado

            # Primeiro seleciona o documento no SEI. A consulta externa pode
            # demorar ou estar indisponível no executável final.
            _clicar_evento_na_arvore(driver, evento_despacho)
            data_posse_sei = consultar_documento_posse_api(evento_despacho)
            data_nomeacao, frase_nomeacao = _exportar_nomeacao_posse(driver)
            
            # TENTATIVA 2: Se os dados vierem vazios, tenta com o ÚLTIMO evento
            if not data_nomeacao or not frase_nomeacao:
                logging.info("Tentativa 1 (Posse - primeiro match) retornou dados vazios. Tentando o último match...")
                evento_posse_alt = encontrar_evento(eventos, target_patterns_posse)
                
                # Só executa se o evento alternativo for diferente do primeiro
                if evento_posse_alt and evento_posse_alt != evento_posse:
                    evento_despacho_alt = _extrair_numero_parenteses(evento_posse_alt)
                    evento_ativo_posse = evento_despacho_alt  # Atualiza o evento selecionado
                    
                    _clicar_evento_na_arvore(driver, evento_despacho_alt)
                    data_posse_sei = consultar_documento_posse_api(evento_despacho_alt)
                    data_nomeacao, frase_nomeacao = _exportar_nomeacao_posse(driver)

            # =====================================================================
            # EXPORTAÇÃO BASEADA NO TIPO DO ARQUIVO E STATUS
            # =====================================================================
            if status == "pendente":
                # Verifica se é um PDF (dados continuam vazios mesmo após as duas tentativas)
                if not data_nomeacao or not frase_nomeacao:
                    logging.warning(f"O arquivo {evento_ativo_posse} (Posse) provavelmente é um PDF. Iniciando download direto do arquivo...")
                    
                    # Substitua no futuro pela função correta de download de PDF
                    # resultado_posse = _download_pdf_posse(driver, evento_ativo_posse)
                    resultado_posse = print("Erro do pdf posse") 
                    
                    if resultado_posse:
                        logging.info(f"Termo de Posse (PDF) baixado com sucesso: {resultado_posse}")
                    else:
                        logging.warning("Falha ao baixar PDF do Termo de Posse")
                
                # Caso contrário, é um documento padrão e segue a exportação normal (impressão via browser)
                else:
                    resultado_posse = _exportar_pdf_documento(driver, caminho_posse, tipo_documento="posse")
                    
                    if resultado_posse:
                        logging.info(f"Posse exportada: {resultado_posse}")
                    else:
                        logging.warning("Falha ao exportar Termo de Posse")
            else:
                resultado_posse = "SUPVF"

        else:
            logging.warning("Termo de Posse não encontrado na árvore")
            
        # =====================================================================

        # === 2. Buscar e exportar TERMO EFETIVO ===
        target_patterns_termo = ["Termo de Efetivo Exercício Professor"]
        
        # Inicia variáveis para não quebrar o return final
        resultado_termo = None
        data_efetivo_exercicio = None
        frase_efetivo_exercicio = None
        caminho_termo = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads\termo_efetivo"
        evento_termo = encontrar_primeiro_evento_termo(eventos, target_patterns_termo)


        if evento_termo:
            evento_despacho = _extrair_numero_parenteses(evento_termo)
            evento_ativo = evento_despacho  # Guarda qual evento está selecionado

            _clicar_evento_na_arvore(driver, evento_despacho)

            data_efetivo_exercicio, frase_efetivo_exercicio, numero_doc = _exportar_efetivo_exercicio(driver)

            # TENTATIVA 2: Se os dados vierem vazios, tenta com o ÚLTIMO evento
            if not data_efetivo_exercicio or not frase_efetivo_exercicio or not numero_doc:
                logging.info("Tentativa 1 (primeiro match) retornou dados vazios. Tentando o último match...")
                evento_termo_alternativo = encontrar_evento(eventos, target_patterns_termo)
                
                # Só executa se o evento alternativo for diferente do primeiro
                if evento_termo_alternativo and evento_termo_alternativo != evento_termo:
                    evento_despacho_alt = _extrair_numero_parenteses(evento_termo_alternativo)
                    evento_ativo = evento_despacho_alt  # Atualiza o evento selecionado
                    
                    _clicar_evento_na_arvore(driver, evento_despacho_alt)
                    data_efetivo_exercicio, frase_efetivo_exercicio, numero_doc = _exportar_efetivo_exercicio(driver)
            
            # =====================================================================
            # EXPORTAÇÃO BASEADA NO TIPO DO ARQUIVO E STATUS
            # =====================================================================
            if status == "pendente":    
                # Verifica se é um PDF (dados continuam vazios mesmo após as tentativas)
                if not data_efetivo_exercicio or not frase_efetivo_exercicio:
                    logging.warning(f"O arquivo {evento_ativo} provavelmente é um PDF. Iniciando download direto do arquivo...")
                    # resultado_termo = _download_pdf_termo_efetivo(driver, evento_ativo)
                    resultado_termo = print("Erro do pdf")
                    if resultado_termo:
                        logging.info(f"Termo Efetivo (PDF) baixado com sucesso: {resultado_termo}")
                    else:
                        logging.warning("Falha ao baixar PDF do Termo de Efetivo Exercício")
                
                # Caso contrário, é um documento padrão e segue a exportação normal
                else:
                    resultado_termo = _exportar_pdf_documento(driver, caminho_termo, tipo_documento="termo_efetivo")
                    
                    if resultado_termo:
                        logging.info(f"Termo Efetivo exportado: {resultado_termo}")
                    else:
                        logging.warning("Falha ao exportar Termo de Efetivo Exercício")
            else:
                resultado_termo = "SUPVF"

        else:
            logging.warning("Termo de Efetivo Exercício não encontrado na árvore")
        return resultado_posse, resultado_termo, data_posse_sei, data_efetivo_exercicio, data_nomeacao, frase_efetivo_exercicio, frase_nomeacao, numero_doc
        
    except Exception as e:
        logging.error(f"Erro no extrair_documentos_sei: {e}")
        return None, None, None, None, None, None, None, None

#############################################################################################
# Sub Execuções
#############################################################################################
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

# # Relaiza o login no SEI 
# def realizar_login_sei(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
#     """
#     Realiza o login no sistema SEI.

#     Args:
#         driver (WebDriver): Instância do WebDriver.
#         exception (bool): Se True, lança exceção em caso de erro.
#         socket (bool): Se True, envia mensagens de erro para o frontend.

#     Returns:
#         bool: Indica se o login foi realizado com sucesso.
#     """

#     # Acessa a página de login
#     driver.get("https://sei.go.gov.br")

#     time.sleep(1)

#     # Verifica se o login foi realizado com sucesso
#     if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:

#         # Retorna True se o login foi realizado com sucesso
#         return True

#     usuario = os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP")
#     senha = os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP")

#     # Envia o usuário
#     clear(driver, (By.ID, "txtUsuario"))
#     send_keys(driver, (By.ID, "txtUsuario"), usuario)

#     # Envia a senha
#     clear(driver, (By.ID, "pwdSenha"))
#     driver.find_element(By.ID, "pwdSenha").send_keys(senha)

#     # Seleciona opção 
#     select_option(driver, (By.ID, "selOrgao"), "SEDUC")

#     # Clica no botão de login
#     click(driver, (By.ID, 'sbmAcessar'))

#     # Verifica se o login foi realizado com sucesso
#     WebDriverWait(driver, 5).until(EC.any_of(
#         EC.presence_of_element_located((By.XPATH, '//*[@id="txtPesquisaRapida"]')),
#         EC.presence_of_element_located((By.XPATH, '//*[text()="Portal: Login ou senha invalidos!"]')),
#         EC.presence_of_element_located((By.XPATH, '//*[text()="Erro solicitando recurso Portal: Login ou senha inv?lidos"]')),))

#     # Verifica se o login foi realizado com sucesso
#     if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:

#         # Retorna True se o login foi realizado com sucesso
#         return True
    
#     # Envia mensagem de erro para o frontend de acordo com a flag socket
#     if socket:
#         socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Tempo de espera excedido.'})

#     # Se o login falhou, lança exceção
#     if exception:
#         raise ErroRealizarLoginSei()
    
#     # Retorna False se o login falhou
#     return False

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

def get_eventos_from_tree(driver):
    """Coleta os textos da árvore mantendo a ordem original do SEI."""
    if not _ir_para_frame_arvore(driver):
        return []
        
    # FIX: Espera explícita para garantir que os nós da árvore foram renderizados no DOM
    try:
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//a[contains(@class, 'documento')] | //span[contains(@class, 'documento')]"))
        )
    except TimeoutException:
        print("Timeout aguardando os elementos da árvore renderizarem.")
        
    # XPath mais abrangente: captura spans e links que contenham texto relevante
    # Inclui tanto documentos com parênteses quanto sem parênteses
    xpath = "//span[contains(@class, 'documento')] | //a[contains(@class, 'documento')] | //span[contains(., '(')] | //a[contains(., '(')] | //span[contains(., 'Termo')] | //a[contains(., 'Termo')]"
    
    elements = driver.find_elements(By.XPATH, xpath)
    
    # Se não encontrou nada, tenta um XPath mais genérico
    if not elements:
        # Pega todos os spans e links que tenham texto significativo
        xpath = "//span[not(ancestor::script)] | //a[not(ancestor::script)]"
        elements = driver.find_elements(By.XPATH, xpath)
    
    # Coletamos o texto bruto
    eventos = [el.text.strip() for el in elements if el.text.strip() and len(el.text.strip()) > 5]
    
    # Remove duplicatas mantendo a ordem
    eventos_unicos = list(dict.fromkeys(eventos))
    
    print(f"Found {len(eventos_unicos)} unique tree elements.")
    
    # DEBUG: mostra todos os eventos encontrados
    print("=== EVENTOS ENCONTRADOS ===")
    for i, texto in enumerate(eventos_unicos):
        print(f"  [{i}] {texto}")
    print("===========================")
    
    return eventos_unicos

def normalize_text(text):
    """Remove acentos, espaços extras e converte para minúsculo, mas preserva parênteses."""
    if not text:
        return ""
    
    # Remove acentos
    text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('ASCII')
    
    # Remove espaços extras e converte para minúsculo
    text = ' '.join(text.split()).lower()
    
    return text

def encontrar_evento(eventos, target_patterns=None):
    """Busca o evento, percorrendo do início ao fim e retornando o ÚLTIMO match (mais recente)."""
    print(f"Searching for the latest target event among {len(eventos)} items...")
    
    if isinstance(target_patterns, str):
        target_patterns = [target_patterns]
    
    ultimo_match = None
    
    for text in eventos:
        for pattern in target_patterns:
            if pattern in text:
                print(f"  ✓ Match found: {text}")
                ultimo_match = text
                
    if ultimo_match:
        print(f"Latest pattern match found: {ultimo_match}")
        return ultimo_match
                
    print("No matching event found.")
    return None

def encontrar_primeiro_evento_termo(eventos, target_patterns=None):
    """Busca o evento, percorrendo do início ao fim e retornando o PRIMEIRO match encontrado."""
    print(f"Searching for the first target event among {len(eventos)} items...")
    
    if isinstance(target_patterns, str):
        target_patterns = [target_patterns]
    
    for text in eventos:
        for pattern in target_patterns:
            if pattern in text:
                print(f"  ✓ First match found: {text}")
                # Interrompe o loop e retorna imediatamente ao encontrar o primeiro
                return text 
                
    print("No matching event found.")
    return None

def _extrair_numero_parenteses(texto):
    """
    Extrai o número do evento.
    - Se tiver parênteses: pega o número DENTRO dos parênteses (ex: 'Despacho 95 (49250469)' → '49250469')
    - Se NÃO tiver parênteses: pega o ÚLTIMO número do texto (ex: 'Termo de Posse 48180015' → '48180015')
    """
    if not texto:
        return None
    
    # PRIORIDADE 1: Tenta padrão com parênteses: "texto (12345678)"
    match = re.search(r'\((\d+)\)', texto)
    if match:
        return match.group(1)
    
    # PRIORIDADE 2: Sem parênteses, pega o ÚLTIMO número no texto
    # Ex: "Termo de Posse 48180015" → "48180015"
    # Ex: "ANEXO 123 (456)" → já foi capturado pela PRIORIDADE 1
    numeros = re.findall(r'\b(\d+)\b', texto)
    if numeros:
        return numeros[-1]  # Último número = ID do documento
    
    return None

def _clicar_evento_na_arvore(driver, target_text):
    _ir_para_frame_arvore(driver)

    # XPath mais amplo e tolerante a atrasos de renderização
    xpath_a = f"//span[contains(text(), '{target_text}')]/.. | //a[contains(., '{target_text}')]"
    
    try:
        # 1. ADICIONE O WAIT AQUI! Sem ele, a main app falha instantaneamente
        elemento_link = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, xpath_a))
        )
        
        # 2. Scroll para o elemento para evitar problemas de viewport na main app
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'instant', block: 'center'});", elemento_link)
        time.sleep(0.5) # Pequena pausa após o scroll
        
        # 3. Clique via JS
        driver.execute_script("arguments[0].click();", elemento_link)
        logging.info(f"Clicou com sucesso no documento: {target_text}")
        
        # 4. Tempo para o iframe da direita (Visualização) carregar o documento
        time.sleep(1.5) 
        
    except TimeoutException:
        logging.error(f"Could not locate event with key '{target_text}' in time.")
        raise Exception(f"Timeout ao tentar clicar no evento {target_text}")
    except Exception as e:
        logging.error(f"Erro inesperado ao clicar na árvore: {str(e)}")
        raise

def _exportar_pdf_documento(driver, caminho_pdf=None, tipo_documento="documento"):
    """
    Clica no botão 'Imprimir Web', depois no botão de download na nova janela.
    O PDF é baixado para o diretório padrão do Chrome e depois movido.
    """
    try:
        os.makedirs(caminho_pdf, exist_ok=True)
        
        # Pega o timestamp ANTES de clicar no download
        inicio_download = time.time()
        
        # 1. Muda para o iframe de conteúdo
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)
        
        # 2. Clica no botão "Imprimir Web"
        wait = WebDriverWait(driver, 10)
        # btn_pdf = wait.until(
        #     EC.element_to_be_clickable((By.XPATH, '//*[@id="divArvoreAcoes"]/a[5]/img'))
        # )

        btn_pdf = wait.until(
            EC.element_to_be_clickable((By.XPATH, '//*[@title="Gerar Arquivo PDF do Documento"] | //*[@alt="Gerar Arquivo PDF do Documento"]'))
        )

        btn_pdf.click()
            
        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)

        # 3. Clica no botão de download
        btn_download = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="divInfraBarraComandosSuperior"]/button[1]'))
        )
        btn_download.click()
        
        # 4. Diretório de download
        download_dir = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads"
        
        # 5. Aguarda o arquivo aparecer (polling com timeout)
        arquivo_baixado = None
        timeout = 15  # segundos
        inicio_espera = time.time()
        
        while time.time() - inicio_espera < timeout:
            # Lista TODOS os PDFs no diretório
            arquivos = [f for f in os.listdir(download_dir) if f.endswith('.pdf')]
            
            if arquivos:
                # Filtra apenas arquivos modificados DEPOIS do início do download
                arquivos_recentes = [
                    f for f in arquivos 
                    if os.path.getmtime(os.path.join(download_dir, f)) > inicio_download
                ]
                
                if arquivos_recentes:
                    # Pega o mais recente
                    arquivo_baixado = sorted(
                        arquivos_recentes,
                        key=lambda f: os.path.getmtime(os.path.join(download_dir, f)),
                        reverse=True
                    )[0]
                    break
            
            time.sleep(0.5)  # Espera meio segundo entre tentativas
        
        if not arquivo_baixado:
            # Fallback: pega qualquer PDF se não encontrou por timestamp
            arquivos = sorted(
                [f for f in os.listdir(download_dir) if f.endswith('.pdf')],
                key=lambda f: os.path.getmtime(os.path.join(download_dir, f)),
                reverse=True
            )
            if arquivos:
                arquivo_baixado = arquivos[0]
        
        if arquivo_baixado:
            caminho_origem = os.path.join(download_dir, arquivo_baixado)
            
            # Gera nome destino
            nome_destino = f"{tipo_documento}.pdf"
            caminho_destino = os.path.join(caminho_pdf, nome_destino)
            
            # Se o destino já existe, apaga primeiro (já que vamos sobrescrever)
            if os.path.exists(caminho_destino):
                os.remove(caminho_destino)
            
            # Move o arquivo
            shutil.move(caminho_origem, caminho_destino)
            
            logging.info(f"PDF salvo em: {caminho_destino}")
            return caminho_destino
        else:
            raise Exception("Nenhum arquivo PDF encontrado no diretório de download")
            
    except Exception as e:
        logging.error(f"Erro ao exportar PDF ({tipo_documento}): {str(e)}")
        
        try:
            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
        except:
            pass
            
        return None
    
def consultar_documento_posse_api(evento_despacho):
    payload={
        "IdUnidade": "12482",
        "ProtocoloDocumento": evento_despacho,
        "SinRetornarAndamentoGeracao": "",
        "SinRetornarAssinaturas": "S",
        "SinRetornarPublicacao": "",
        "SinRetornarCampos": "",
        "SinRetornarBlocos": "",
    }

    try:
        resp = requests_session.post(
            f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento",
            json=payload,
            timeout=15
        )
    except Exception as e:
        logging.warning(f"Não foi possível consultar o documento de posse na API: {e}")
        return None

    if resp.status_code == 200:
        dados_consulta = resp.json()
        if dados_consulta.get("status") == "success":
            data = dados_consulta.get("data", {})
            
            # Extrai dados básicos
            numero_processo = data.get("ProcedimentoFormatado")
            documento_formatado = data.get("DocumentoFormatado")
            link_acesso = data.get("LinkAcesso")
            
            # Busca a assinatura do Secretário ou Subsecretário
            assinaturas = data.get("Assinaturas", [])
            data_assinatura = None
            assinante_nome = None
            cargo_assinante = None
            
            cargos_alvo = ["Secretário (a) de Estado", "Subsecretário (a)"]
            
            for assinatura in assinaturas:
                cargo = assinatura.get("CargoFuncao", "")
                if cargo in cargos_alvo:
                    data_hora_completa = assinatura.get("DataHora", "")
                    if data_hora_completa:
                        # Extrai apenas a parte dd/mm/yyyy
                        data_assinatura = data_hora_completa.split(" ")[0]
                        assinante_nome = assinatura.get("Nome")
                        cargo_assinante = cargo
                    break  # Pega o primeiro encontrado (geralmente o último a assinar)
            
            return data_assinatura
        else:
            return {"status": "error", "message": dados_consulta.get("message", "Erro na consulta")}
    else:
        return {"status": "error", "message": f"Erro HTTP {resp.status_code}: {resp.text}"}
    
def _exportar_nomeacao_posse(driver):
    """
    Navega pelos frames do SEI para ler o texto do documento.
    Extrai: Data do Decreto de Nomeação e a Frase completa de nomeação.
    Retorna um dicionário com os dados extraídos.
    """
    try:
        # 1. Alterna para os frames de conteúdo do documento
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

        # --- EXTRAÇÃO : DATA E FRASE DE NOMEAÇÃO ---
        # Esta regex captura a frase inteira e isola a primeira data em um grupo
        # Explicação:
        # (nomead[ao](?:\(a\))? -> Captura nomeado, nomeada ou nomeado(a)
        # [\s,]*pelo\s+decreto\s+de\s+ -> Lida com vírgulas e espaços opcionais
        # (\d{2}/\d{2}/\d{4}) -> Grupo 2: Captura a data do decreto
        # .*?Diário\s+Oficial\s+nº\s+[\d.]+ -> Busca até o número do D.O.
        # (?:[\s,]*de\s*\d{2}/\d{2}/\d{4})? -> Captura opcionalmente a data de publicação do D.O.
        pattern = r"(nomead[ao](?:\(a\))?[\s,]*pelo\s+decreto\s+de\s+(\d{2}/\d{2}/\d{4}).*?Diário\s+Oficial\s+nº\s+[\d.]+(?:[\s,]*de\s*\d{2}/\d{2}/\d{4})?)"
        
        match = re.search(pattern, document_text, re.IGNORECASE | re.DOTALL)
        
        if match:
            frase_nomeacao = match.group(1).strip()
            data_nomeacao_posse = match.group(2).strip()
            logging.info(f"FRASE EXTRAÍDA: {frase_nomeacao}")
            logging.info(f"DATA EXTRAÍDA: {data_nomeacao_posse}")
        else:
            frase_nomeacao = None
            data_nomeacao_posse = None
            logging.warning("Informações de nomeação não encontradas no texto.")

        return data_nomeacao_posse, frase_nomeacao

    except Exception as e:
        logging.error(f"Erro ao extrair informações do documento SEI: {e}")
        return {"data_nomeacao_posse": None, "frase_nomeacao": None}
    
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

# def _exportar_efetivo_exercicio(driver):
#     """
#     Navega pelos frames do SEI para ler o texto do documento.
#     Extrai: Data do Termo de Efetivo Exercício e a frase de fundamentação.
#     Retorna um dicionário com os dados extraídos.
#     """
#     try:
#         # 1. Alterna para os frames de conteúdo do documento
#         driver.switch_to.default_content()
#         parent_iframe = WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
#         )
#         driver.switch_to.frame(parent_iframe)

#         document_iframe = WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
#         )
#         driver.switch_to.frame(document_iframe)

#         document_body = WebDriverWait(driver, 10).until(
#             EC.presence_of_element_located((By.XPATH, '/html/body'))
#         )
#         document_text = document_body.text

#         # --- EXTRAÇÃO : DATA E FRASE DO EFETIVO EXERCÍCIO ---
#         # Regex que captura desde "com fulcro" até a data "a partir de dd/mm/aaaa"
#         # Explicação:
#         # (com\s+fulcro.*?a\s+partir\s+de\s+(\d{2}/\d{2}/\d{4}))
#         # Group 1: Frase completa
#         # Group 2: Apenas a data
#         termo_pattern = r"(com\s+fulcro.*?a\s+partir\s+de\s+(\d{2}/\d{2}/\d{4}))"
#         termo_match = re.search(termo_pattern, document_text, re.IGNORECASE | re.DOTALL)
        
#         if termo_match:
#             frase_efetivo_exercicio = termo_match.group(1).strip()
#             data_efetivo_exercicio = termo_match.group(2).strip()
#             logging.info(f"FRASE EXTRAÍDA: {frase_efetivo_exercicio}")
#             logging.info(f"DATA DO EFETIVO EXERCÍCIO: {data_efetivo_exercicio}")
#         else:
#             frase_efetivo_exercicio = None
#             data_efetivo_exercicio = None
#             logging.warning("Informações de efetivo exercício não encontradas no texto.")

#         return data_efetivo_exercicio, frase_efetivo_exercicio

#     except Exception as e:
#         logging.error(f"Erro ao extrair informações do documento SEI: {e}")
#         return {"data_efetivo_exercicio": None, "frase_efetivo_exercicio": None}

def _exportar_efetivo_exercicio(driver):
    """
    Navega pelos frames do SEI para ler o texto do documento.
    Extrai: Data do Termo de Efetivo Exercício, a frase de fundamentação e o número do documento.
    Retorna os dados extraídos.
    """
    try:
        # 1. Alterna para os frames de conteúdo do documento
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

        # --- EXTRAÇÃO : DATA E FRASE DO EFETIVO EXERCÍCIO ---
        termo_pattern = r"(com\s+fulcro.*?a\s+partir\s+de\s+(\d{2}/\d{2}/\d{4}))"
        termo_match = re.search(termo_pattern, document_text, re.IGNORECASE | re.DOTALL)
        
        if termo_match:
            frase_efetivo_exercicio = termo_match.group(1).strip()
            data_efetivo_exercicio = termo_match.group(2).strip()
            logging.info(f"FRASE EXTRAÍDA: {frase_efetivo_exercicio}")
            logging.info(f"DATA DO EFETIVO EXERCÍCIO: {data_efetivo_exercicio}")
        else:
            frase_efetivo_exercicio = None
            data_efetivo_exercicio = None
            logging.warning("Informações de efetivo exercício não encontradas no texto.")

        # --- EXTRAÇÃO : NÚMERO DO DOCUMENTO ---
        numero_doc = None
        # Captura sequências como "671/2023" logo após o título do documento
        doc_pattern = r"TERMO DE EFETIVO EXERCÍCIO[^\d]*(\d+/\d{4})"
        doc_match = re.search(doc_pattern, document_text, re.IGNORECASE)
        
        if doc_match:
            numero_doc = doc_match.group(1).strip()
            logging.info(f"NÚMERO DO DOCUMENTO EXTRAÍDO: {numero_doc}")
        else:
            logging.warning("Número do documento não encontrado no texto.")

        return data_efetivo_exercicio, frase_efetivo_exercicio, numero_doc

    except Exception as e:
        logging.error(f"Erro ao extrair informações do documento SEI: {e}")
        # Ajustado para retornar 3 valores nulos, mantendo a compatibilidade do desempacotamento
        return None, None, None