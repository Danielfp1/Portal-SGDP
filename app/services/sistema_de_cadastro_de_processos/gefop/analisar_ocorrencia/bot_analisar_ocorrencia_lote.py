import logging
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.utils.selenium_utils import iniciar_chrome, click_on_invisible_element
from app.services.sistema_de_cadastro_de_processos.gefop.analisar_ocorrencia.bot_analisar_ocorrencia import (
    bot_analisar_ocorrencia_rhnet,
)

from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo

def bot_analisar_ocorrencia_rhnet_lote(processos, mes, ano):
    """Executa a análise de ocorrências no RHNet para cada processo usando um único navegador."""
    resultados = []
    driver = None

    try:
        driver = iniciar_chrome()
        driver.maximize_window()

        if not realizar_login(driver):
        # if not realizar_login_portal_antigo(driver):
            logging.error("Login to RHnet failed.")
            return {"success": False, "message": "Falha no login do RHNet (Expresso)."}

        WebDriverWait(driver, 30).until(
            EC.any_of(EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]')))
        )

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        time.sleep(1)

        janela_principal = driver.current_window_handle

        for processo in processos:
            processo_id = processo.get("processo")
            try:
                # Garante que apenas a janela principal esteja aberta antes de iniciar o próximo processo
                try:
                    for w in list(driver.window_handles):
                        if w != janela_principal:
                            driver.switch_to.window(w)
                            driver.close()
                    driver.switch_to.window(janela_principal)
                    driver.switch_to.default_content()
                except Exception:
                    pass

                resultado = bot_analisar_ocorrencia_rhnet(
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
                "superintendente_id": processo.get("superintendente_id"),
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
