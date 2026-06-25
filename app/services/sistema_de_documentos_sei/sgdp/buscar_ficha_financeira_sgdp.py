import logging
from app.services.sistema_de_cadastro_de_processos.suap.utils import save_failed_process

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager

from app.services.sistema_de_documentos_sei.sgdp.bot_rhnet import automate_RHnet
from app.services.sistema_de_documentos_sei.sgdp.sei import upload_Ficha_Financeira

logging.getLogger('WDM').setLevel(logging.WARNING)

def buscar_ficha_rhnet_sgdp(dados):
    download_folder = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\pdf_temp"
    idUnidade = "15916" # ID da Unidade SGDP no SEI

    # Dicionário de controle para o Front-end
    steps = {
        "rhnet": "pending",
        "upload_ficha": "pending"
    }

    try:
        driver = start_new_driver_session(download_folder)

        cpf = dados.get("cpf_servidor")
        numero_processo = dados.get("numero_processo")
        periodo = dados.get("periodo")

        download_folder_extracted, filename, ano_ini, ano_fim = automate_RHnet(
            cpf_number=cpf,
            driver=driver,
            periodo=periodo,
            download_folder=download_folder
        )

        if not download_folder_extracted:
            steps["rhnet"] = "failed"
            save_failed_process(numero_processo)
            return {'success': False, 'message': 'Falha no RHnet', 'steps': steps}
        steps["rhnet"] = "success"


        # 6. UPLOAD FICHA FINANCEIRA
        if upload_Ficha_Financeira(download_folder_extracted, numero_processo, idUnidade, filename, cpf, periodo, download_folder, ano_ini, ano_fim):
            steps["upload_ficha"] = "success"
        else:
            steps["upload_ficha"] = "failed"
            save_failed_process(numero_processo)
            raise Exception("Falha no upload da Ficha Financeira.")
        
        return {'success': True, 'message': 'Ficha Financeira processada com sucesso!', 'steps': steps}
        
    except Exception as e:
        logging.error(f"Erro no processo {numero_processo}: {str(e)}")
        return {'success': False, 'message': str(e), 'steps': steps}
    finally:
        if driver:
            driver.quit()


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