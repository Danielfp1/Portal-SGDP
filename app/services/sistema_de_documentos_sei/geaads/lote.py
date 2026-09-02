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

def executar_lote_geaads_service(lista_vinculos, credentials=None, assinatura_supervisora=None, cargo_supervisora=None, nome_gerente=None, cargo_gerente=None,
        assinatura_secretaria=None,
        cargo_secretaria=None,
        assinatura_gerente_geaads=None,
        cargo_gerente_geaads=None,
        nome_superintendente_sgdp=None,
        cargo_superintendente_sgdp=None,
        tipo_lote=None,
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

            # if not realizar_login(driver, exception=False):
            #     raise Exception("Falha crítica no login do SEI.")

            # Passa as credenciais para a função de login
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
                resultado_individual = gerar_procedimento_docs(dados_vinculo, driver=driver, assinatura_supervisora=assinatura_supervisora, cargo_supervisora=cargo_supervisora, nome_gerente=nome_gerente, cargo_gerente=cargo_gerente,
                    assinatura_secretaria=assinatura_secretaria,
                    cargo_secretaria=cargo_secretaria,
                    assinatura_gerente_geaads=assinatura_gerente_geaads,
                    cargo_gerente_geaads=cargo_gerente_geaads,
                    nome_superintendente_sgdp=nome_superintendente_sgdp,
                    cargo_superintendente_sgdp=cargo_superintendente_sgdp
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