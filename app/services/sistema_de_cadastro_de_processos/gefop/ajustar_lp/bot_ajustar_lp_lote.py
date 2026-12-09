import logging
from app.utils.selenium_utils import iniciar_chrome
from app.services.sistema_de_cadastro_de_processos.gefop.ajustar_lp.bot_ajustar_lp import automate_RHnet_lps
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.utils.selenium_utils import click_on_invisible_element

from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo


from app.utils.selenium_utils import iniciar_chrome


def bot_ajustar_lp_rhnet(processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=None):
    driver_proprio = False
    try:
        if driver is None:
            driver = iniciar_chrome()
            driver_proprio = True

        # 1. CONSULTA RHNET (Expresso)
        resultado_rhnet = automate_RHnet_lps(
            processo=processo,
            cpf_number=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_publicacao=data_publicacao,
            mes=mes,
            ano=ano,
            driver=driver
        )

        if not resultado_rhnet.get('success'):
            return resultado_rhnet

        return {'success': True, 'message': 'RHNet finalizado com sucesso.', 'data': resultado_rhnet.get('data', {})}

    except Exception as e:
        logging.error(f"Erro no processo {processo}: {str(e)}")
        return {'success': False, 'message': str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()

def bot_ajustar_lp_rhnet_lote(processos, mes, ano):
    """Executa o ajuste RHNet para cada processo usando um único navegador."""
    resultados = []
    driver = None

    try:
        driver = iniciar_chrome()
        driver.maximize_window()

        if not realizar_login(driver):
        # if not realizar_login_portal_antigo(driver):
            logging.error("Login to RHnet failed.")
            return {'success': False, 'message': "Falha no login do RHNet (Expresso)."}


        WebDriverWait(driver, 30).until(EC.any_of(
                EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))))

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        
        time.sleep(1)

        for processo in processos:
            processo_id = processo.get("processo")
            try:
                resultado = bot_ajustar_lp_rhnet(
                    processo=processo_id,
                    cpf=processo.get("cpf"),
                    vinculo=processo.get("vinculo"),
                    tipo_aposentadoria=processo.get("tipo_aposentadoria"),
                    portaria=processo.get("portaria"),
                    data_publicacao=processo.get("data_publicacao"),
                    mes=mes,
                    ano=ano,
                    driver=driver,
                )
            except Exception as exc:
                logging.exception("Erro no processo %s durante lote RHNet", processo_id)
                resultado = {"success": False, "message": str(exc)}

            resultados.append({
                "processo": processo_id,
                "success": resultado.get("success", False),
                "message": resultado.get("message", ""),
                "data": resultado.get("data", {}),
            })

        return resultados

    except Exception as e:
        logging.exception("Erro crítico na execução do lote RHNet")
        if not resultados:
            raise
        return resultados
    finally:
        if driver:
            driver.quit()