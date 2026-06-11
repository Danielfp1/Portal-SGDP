# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager

# Imports locais
from app.services.sistema_de_documentos_sei.sgdp.bot_mdl import baixar_modulacoes, consultar_vinculos_rhnet
from app.services.sistema_de_documentos_sei.sgdp.sei import upload_Anexo_Modulacao


################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def buscar_modulacao_sgdp(dados):
    download_folder = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\pdf_temp_modulacao"

    driver = start_new_driver_session(download_folder)

    idUnidade = "15916"
    cpf = dados.get("cpf_servidor")
    numero_processo = dados.get("numero_processo")
    periodo = dados.get("periodo")

    # 1. Busca os vínculos no RHnet
    resultado_rhnet  = consultar_vinculos_rhnet(cpf, driver)
    if not resultado_rhnet or resultado_rhnet.get("status") != "success":
        return {"status": "error", "message": "Não foi possível buscar os vínculos desse servidor."}
    
    # 2. Extrai a LISTA de vínculos
    lista_vinculos = resultado_rhnet.get("vinculos", [])
    if not lista_vinculos:
        return {"status": "error", "message": "Servidor não possui vínculos ativos ou registrados."}

    # 3. Chama o serviço passando a LISTA e o PERÍODO
    download_folder_extracted, filename = baixar_modulacoes(lista_vinculos, periodo, download_folder, driver)
    if not all([download_folder_extracted, filename]):
        return {"status": "error", "message": "Não foi possível baixar as modulações desse servidor."}
    
    # 4. Faz o upload para o SEI
    if not upload_Anexo_Modulacao(download_folder_extracted, numero_processo, idUnidade, filename, cpf, periodo, download_folder):
        return {"status": "error", "message": "Não foi possível fazer o upload da modulação no SEI."}

    return {"status": "success", "message": "ANEXO Modulação Gerado com sucesso ", "vinculo(s)": lista_vinculos}


# Funções de apoio
def start_new_driver_session(download_dir=None):
    options = webdriver.ChromeOptions()
    options.add_experimental_option('excludeSwitches', ['enable-logging'])

    # Configurações de preferências do Chrome
    prefs = {
        "download.prompt_for_download": False,  # Desativa a pergunta "Onde salvar"
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True, # Força o download de PDF em vez de abrir no browser
        "safebrowsing.enabled": True # Evita avisos de "Este arquivo pode danificar seu computador"
    }
    
    if download_dir:
        # A chave correta para o diretório de download padrão é esta:
        prefs["download.default_directory"] = download_dir
        
    options.add_experimental_option("prefs", prefs)
    
    # Argumentos adicionais para estabilidade
    options.add_argument("--kiosk-printing")
    options.add_argument("--disable-extensions")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = ChromeService(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.maximize_window()

    return driver