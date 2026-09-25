import logging
from app.services.sistema_de_documentos_sei.geaads.geral import gerar_procedimento_docs, start_new_driver_session
from app.config.requests import requests_session
import os
from app.services.sistema_de_documentos_sei.geaads.sub_execs.exportar_doc_sei import verificar_por_aviso, UNIT_SIGLA
from app.utils.sei_utils import realizar_login


from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
from app.utils.sei_utils import click, send_keys, clear, verificar_por_aviso, select_option
from app.config.socketio import socketio
from app.utils.exceptions import ErroRealizarLoginSei

def executar_lote_geaads_service(lista_vinculos, credentials=None, assinatura_supervisora=None, cargo_supervisora=None, nome_gerente=None, cargo_gerente=None,
        assinatura_secretaria=None,
        cargo_secretaria=None,
        assinatura_gerente_geaads=None,
        cargo_gerente_geaads=None,
        nome_superintendente_sgdp=None,
        cargo_superintendente_sgdp=None,
        tipo_lote=None,
        num_bloco_assinatura_supvf=None,
        num_bloco_assinatura_geaads_sgdp=None,
        num_bloco_assinatura_geaads_gab=None,
        num_bloco_interno_geaads=None
    ):
    """
    Executa a automação para uma lista de vínculos em lote.
    """
    resultados = []
    driver = None
    download_dir = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads"

    try:
        # Inicia o driver uma única vez para o lote
        # if tipo_lote not in ["numero_portaria"]:
        if tipo_lote != "doc_supvf" and tipo_lote != "numero_portaria":
            driver = start_new_driver_session(download_dir)

            if not realizar_login(driver, exception=False):
                raise Exception("Falha crítica no login do SEI.")

            # Passa as credenciais para a função de login
            # if not realizar_login_sei(driver, credentials=credentials, exception=False, socket=False):
            #     raise Exception('Login falhou no SEI. Verifique suas credenciais.')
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
                resultado_individual = gerar_procedimento_docs(dados_vinculo, driver=driver, assinatura_supervisora=assinatura_supervisora, cargo_supervisora=cargo_supervisora, nome_gerente=nome_gerente, cargo_gerente=cargo_gerente,
                    assinatura_secretaria=assinatura_secretaria,
                    cargo_secretaria=cargo_secretaria,
                    assinatura_gerente_geaads=assinatura_gerente_geaads,
                    cargo_gerente_geaads=cargo_gerente_geaads,
                    nome_superintendente_sgdp=nome_superintendente_sgdp,
                    cargo_superintendente_sgdp=cargo_superintendente_sgdp,
                    num_bloco_assinatura_supvf=num_bloco_assinatura_supvf,
                    num_bloco_assinatura_geaads_sgdp=num_bloco_assinatura_geaads_sgdp,
                    num_bloco_assinatura_geaads_gab=num_bloco_assinatura_geaads_gab,
                    num_bloco_interno_geaads=num_bloco_interno_geaads
                )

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

# Adicione 'credentials=None' na assinatura
def realizar_login_sei(driver: webdriver, credentials: dict = None, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema SEI.

    Args:
        driver (WebDriver): Instância do WebDriver.
        credentials (dict): Credenciais do usuário (ex: {'usuario': '...', 'senha': '...'}).
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://sei.go.gov.br")
    time.sleep(1)

    # Verifica se já está logado
    if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:
        return True

    # =================================================================
    # VERIFICA DE ONDE VEM AS CREDENCIAIS (Modal JS ou Arquivo .env)
    # =================================================================
    if credentials and isinstance(credentials, dict):
        usuario = credentials.get("usuario")
        senha = credentials.get("senha")
    else:
        # Fallback para o arquivo .env
        usuario = os.getenv("usuario_SEI")
        senha = os.getenv("senha_SEI")

    if not usuario or not senha:
        if exception:
            raise Exception("Credenciais não fornecidas para o login do SEI.")
        return False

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

    # Verifica se o login foi realizado com sucesso ou falhou
    try:
        WebDriverWait(driver, 15).until(EC.any_of(
            EC.presence_of_element_located((By.XPATH, '//*[@id="txtPesquisaRapida"]')),
            EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Login ou senha inv")]')), # Busca genérica para capturar erros de texto
        ))
    except TimeoutException:
        pass # Ignora o timeout para cair na validação abaixo

    # Verifica se o elemento de sucesso existe na tela
    if len(driver.find_elements(By.XPATH, '//*[@id="txtPesquisaRapida"]')) == 1:
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'SEI', 'message': 'Credenciais inválidas ou erro no sistema.'})

    # Se o login falhou, lança exceção
    if exception:
        raise ErroRealizarLoginSei()
    
    return False