from app.config.requests import requests_session
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from app.services.sistema_de_documentos_sei.geaads.sub_execs.gerar_procedimento_docs import *
from app.services.sistema_de_documentos_sei.geaads.sub_execs.exportar_doc_sei import *
import pandas as pd
import os

idUnidade = "16003" # 12482
download_dir = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads"

def gerar_procedimento_docs(dados_vinculo, driver=None, assinatura_supervisora=None, cargo_supervisora=None, nome_gerente=None, cargo_gerente=None,
        assinatura_secretaria=None,
        cargo_secretaria=None,
        assinatura_gerente_geaads=None,
        cargo_gerente_geaads=None,
        nome_superintendente_sgdp=None,
        cargo_superintendente_sgdp=None,
        num_bloco_assinatura_supvf=None,
        num_bloco_assinatura_geaads_sgdp=None,
        num_bloco_assinatura_geaads_gab=None,
        num_bloco_interno_geaads=None
    ):

    processo = dados_vinculo.get("processo")
    vinculo_id = dados_vinculo.get("vinculo_id")
    processo_gerado = dados_vinculo.get("processo_api")
    nome_servidor = dados_vinculo.get("nome")
    vinculo = dados_vinculo.get("vinculo")
    cargo = dados_vinculo.get("cargo_nome")
    cre = dados_vinculo.get("cre")
    municipio = dados_vinculo.get("municipio")
    lotacao = dados_vinculo.get("unidade_nome")
    formacao_avancada = dados_vinculo.get("formacao_avancada")
    letra_servidor = dados_vinculo.get("letra")
    # data_posse_sei = dados_vinculo.get("data_posse_sei")
    # data_efetivo_sei = dados_vinculo.get("data_efetivo_sei")
    cpf_servidor = dados_vinculo.get("cpf")
    status = dados_vinculo.get("status")
    numero_portaria = dados_vinculo.get("numero_portaria")
    data_efetivo_exercicio = dados_vinculo.get("data_efetivo_sei")
    data_nomeacao = dados_vinculo.get("data_nomeacao_sei")
    frase_efetivo_exercicio = dados_vinculo.get("frase_efetivo_exercicio")
    frase_nomeacao = dados_vinculo.get("frase_nomeacao")
    numero_doc = dados_vinculo.get("numero_doc_termo_efetivo")
    caminho_consolidado = dados_vinculo.get("caminho_consolidado")
    caminho_parecer = dados_vinculo.get("caminho_parecer")

    # Dicionário de controle para o Front-end
    steps = {
        "rhnet": "pending",
        "merge": "pending",
        "extracao_sei": "pending",
        "edital": "pending",
        "portaria_diario": "pending",
        "upload_ficha": "pending",
        "apostila": "pending"
    }
        # "despacho": "pending"
    
    driver_proprio = False 

    try:
        if status != "doc_supvf" and status != "numero_portaria":
            if driver is None:
                driver = start_new_driver_session(download_dir)
                driver_proprio = True
            # Webscrap Selenium SEI
            diretorio_posse, diretorio_termo, data_posse_sei, data_efetivo_exercicio, data_nomeacao, frase_efetivo_exercicio, frase_nomeacao, numero_doc = extrair_documentos_sei(driver, processo, status, vinculo_id)
            if not all([diretorio_posse, diretorio_termo, data_posse_sei, data_efetivo_exercicio, data_nomeacao, frase_efetivo_exercicio, frase_nomeacao, numero_doc]):
                return {"status": "error", "message": str(e)}

            if status == "pendente":
                # Registrar no banco de dados
                payload = {
                    "vinculo_id": vinculo_id,
                    "data_posse_sei": data_posse_sei,
                    "data_efetivo_exercicio": data_efetivo_exercicio,
                    "data_nomeacao": data_nomeacao,
                    "frase_termo_efetivo": frase_efetivo_exercicio,
                    "frase_termo_posse": frase_nomeacao,
                    "numero_doc_termo_efetivo": numero_doc
                }

                response = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/registrar_dados_webscrap",
                    json=payload
                )

                if response.status_code != 200:
                    return {"status": "error", "message": f"Erro ao registrar dados: {response.text}"}


                if not processo_gerado:
                    # Gerar Procedimento
                    processo_gerado = gerar_procedimento(idUnidade, vinculo_id)

            # 2
            # Incluir Documentos
            # diretorio_posse = "teste"
            # diretorio_termo = "teste"
            # data_efetivo_exercicio = "teste"
            # data_nomeacao = "teste"
            # frase_efetivo_exercicio = "teste"
            # frase_nomeacao = "teste"

            gerar_primeiros_docs(diretorio_posse=diretorio_posse, diretorio_termo=diretorio_termo, idUnidade=idUnidade, processo_gerado=processo_gerado,
                nome_servidor=nome_servidor, vinculo=vinculo, cargo=cargo, cre=cre, formacao_avancada=formacao_avancada, letra_servidor=letra_servidor, cpf_servidor=cpf_servidor,
                lotacao=lotacao, municipio=municipio, data_efetivo_exercicio=data_efetivo_exercicio, data_nomeacao=data_nomeacao, frase_efetivo_exercicio=frase_efetivo_exercicio, frase_nomeacao=frase_nomeacao,
                status=status, vinculo_id=vinculo_id,
                assinatura_supervisora=assinatura_supervisora, cargo_supervisora=cargo_supervisora, nome_gerente=nome_gerente, cargo_gerente=cargo_gerente, numero_doc=numero_doc,
                num_bloco_assinatura_supvf=num_bloco_assinatura_supvf, caminho_parecer=caminho_parecer, caminho_consolidado=caminho_consolidado
            )

            return {"status": "success"}
        
        elif status == "numero_portaria":
            gerar_primeiros_docs(idUnidade=idUnidade, processo_gerado=processo_gerado,
                nome_servidor=nome_servidor, vinculo=vinculo, cargo=cargo, cre=cre, formacao_avancada=formacao_avancada, letra_servidor=letra_servidor, cpf_servidor=cpf_servidor,
                lotacao=lotacao, municipio=municipio, data_efetivo_exercicio=data_efetivo_exercicio, data_nomeacao=data_nomeacao, frase_efetivo_exercicio=frase_efetivo_exercicio, frase_nomeacao=frase_nomeacao,
                status=status, vinculo_id=vinculo_id,
                assinatura_supervisora=assinatura_supervisora, cargo_supervisora=cargo_supervisora, nome_gerente=nome_gerente, cargo_gerente=cargo_gerente, numero_doc=numero_doc,
                num_bloco_assinatura_supvf=num_bloco_assinatura_supvf, caminho_parecer=caminho_parecer, caminho_consolidado=caminho_consolidado
            )

            return {"status": "success"}

        elif status == "doc_supvf":
            gerar_portaria_despacho(processo_gerado, nome_servidor, cpf_servidor, vinculo_id, numero_portaria, cre,
                assinatura_secretaria=assinatura_secretaria,
                cargo_secretaria=cargo_secretaria,
                assinatura_gerente_geaads=assinatura_gerente_geaads,
                cargo_gerente_geaads=cargo_gerente_geaads,
                nome_superintendente_sgdp=nome_superintendente_sgdp,
                cargo_superintendente_sgdp=cargo_superintendente_sgdp,
                num_bloco_assinatura_geaads_sgdp=num_bloco_assinatura_geaads_sgdp,
                num_bloco_assinatura_geaads_gab=num_bloco_assinatura_geaads_gab,
                num_bloco_interno_geaads=num_bloco_interno_geaads
            )

            return {"status": "success"}

    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()

def start_new_driver_session(download_dir=None):
    """
    Starts a new Selenium WebDriver session with automatic ChromeDriver management.
    
    Args:
        download_dir (str, optional): The absolute path for the download directory. 
                                      Defaults to None, which uses the browser's default.
    
    Returns:
        webdriver.Chrome: The configured WebDriver instance.
    """

    options = webdriver.ChromeOptions()
    options.add_experimental_option('excludeSwitches', ['enable-logging'])

    prefs = {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True 
    }
    
    if download_dir:
        prefs["download.default_directory"] = download_dir
        
    options.add_experimental_option("prefs", prefs)
    options.add_argument("--kiosk-printing")

    service = ChromeService(ChromeDriverManager().install())
    
    driver = webdriver.Chrome(service=service, options=options)
    driver.maximize_window()

    return driver

def start_new_driver_session(download_dir=None):
    options = webdriver.ChromeOptions()
    options.add_experimental_option('excludeSwitches', ['enable-logging'])

    prefs = {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True 
    }

    if download_dir:
        prefs["download.default_directory"] = download_dir
        
    options.add_experimental_option("prefs", prefs)
    
    # ADD THESE MISSING FLAGS
    options.add_argument("--kiosk-printing")
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    # REMOVE ChromeDriverManager().install()
    driver = webdriver.Chrome(options=options)
    driver.maximize_window()

    return driver

# def start_new_driver_session(download_dir=None):
#     """
#     Starts a new Selenium WebDriver session with automatic ChromeDriver management.
    
#     Args:
#         download_dir (str, optional): The absolute path for the download directory. 
#                                       Defaults to None, which uses the browser's default.
    
#     Returns:
#         webdriver.Chrome: The configured WebDriver instance.
#     """

#     options = webdriver.ChromeOptions()
#     options.add_experimental_option('excludeSwitches', ['enable-logging'])

#     prefs = {
#         "download.prompt_for_download": False,
#         "download.directory_upgrade": True,
#         "plugins.always_open_pdf_externally": True 
#     }
    
#     if download_dir:
#         prefs["savefile.default_directory"] = download_dir
        
#     options.add_experimental_option("prefs", prefs)
#     options.add_argument("--kiosk-printing")

#     service = ChromeService(ChromeDriverManager().install())
    
#     driver = webdriver.Chrome(service=service, options=options)
#     driver.maximize_window()

#     return driver