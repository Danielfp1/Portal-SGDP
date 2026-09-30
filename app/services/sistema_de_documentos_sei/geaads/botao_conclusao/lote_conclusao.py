import json
import logging
from selenium import webdriver
from app.config.requests import requests_session
import os
from app.services.sistema_de_documentos_sei.geaads.sub_execs.exportar_doc_sei import verificar_por_aviso
from app.utils.sei_utils import realizar_login
from app.services.sistema_de_documentos_sei.geaads.botao_conclusao.extrair_portaria_e_enviar import extrair_portarias_e_enviar
import tempfile

def executar_conclusao_lote_service(lista_vinculos, diretorios):
    """
    Executa a automação para uma lista de vínculos em lote.
    """
    resultados = []
    driver = None
    # download_dir = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads"
    # Cria/usa diretório temporário LOCAL seguro em qualquer máquina Windows/Linux
    download_dir = os.path.join(tempfile.gettempdir(), "sgdp_sei_downloads")
    os.makedirs(download_dir, exist_ok=True)

    try:
        # Inicia o driver uma única vez para o lote

        driver = start_new_driver_session(download_dir)

        if not realizar_login(driver, exception=False):
            raise Exception("Falha crítica no login do SEI.")
        
        verificar_por_aviso(driver)

        for item in lista_vinculos:
            vinculo_id = item.get("vinculo_id")
            logging.info(f"Iniciando processamento em lote para vinculo_id: {vinculo_id}")

            try:
                # 1. Busca os dados completos do vínculo via API interna
                response = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_processo_geaads",
                    json={"vinculo_id": vinculo_id}
                )

                if response.status_code != 200:
                    raise Exception(f"Erro ao buscar dados: {response.text}")

                dados_vinculo = response.json().get("data", {})

                # 2. Chama a execução principal passando o driver ativo
                # O parâmetro driver=driver impede que a função abra/feche um novo browser
                resultado_individual = extrair_portarias_e_enviar(dados_vinculo, driver=driver, download_dir=download_dir, diretorios=diretorios)

                resultados.append({
                    "vinculo_id": vinculo_id,
                    "status": resultado_individual.get("status", "success"),
                })

            except Exception as e:
                logging.error(f"Erro no vínculo {vinculo_id}: {str(e)}")
                resultados.append({
                    "vinculo_id": vinculo_id,
                    "status": "error",
                    "message": str(e)
                })

    except Exception as e:
        logging.error(f"Erro crítico no lote: {str(e)}")
    finally:
        if driver:
            driver.quit()

    return resultados

def start_new_driver_session(download_dir):
    options = webdriver.ChromeOptions()
    
    appState = {
        "recentDestinations": [
            {
                "id": "Save as PDF",
                "origin": "local",
                "account": ""
            }
        ],
        "selectedDestinationId": "Save as PDF",
        "version": 2
    }
    
    prefs = {
        "download.default_directory": download_dir,
        "savefile.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "printing.print_preview_sticky_settings.appState": json.dumps(appState)
    }
    
    options.add_experimental_option("prefs", prefs)
    
    # Previne janelas de impressão e popups
    options.add_argument('--kiosk-printing')
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    # Desativa atualizações em segundo plano e notificações de serviço do Chrome que travavam no perfil do usuário
    options.add_argument('--disable-component-update')
    options.add_argument('--disable-background-networking')
    options.add_argument('--disable-sync')
    options.add_argument('--disable-default-apps')
    options.add_argument('--log-level=3')  # Suprime warnings desnecessários do console

    driver = webdriver.Chrome(options=options)
    driver.maximize_window()
    
    return driver