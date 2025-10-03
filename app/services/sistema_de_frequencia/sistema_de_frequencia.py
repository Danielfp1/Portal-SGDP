# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros

# Imports locais
from app.utils.sfr_utils import *
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.formatacoes_utils import formatar_cpf
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def executar_alteracoes_sfr() -> None:
    """
    Executa as alterações sugeridas no Sistema de Frequência (SFR).
    """

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_pendencias", json={"query": None, "status": "Pendente de execução"})
    json = response.json()
    pendencias = json.get("data", [])

    # Inicia o navegador
    driver = iniciar_chrome()
    realizar_login_portal_antigo(driver)
    acessar_sfr(driver, portal='Portal Antigo')

    # Executa as alterações
    for pendencia in pendencias:
        match pendencia["tipo"]:
            case "Inclusão":
                resposta_do_sistema = incluir(pendencia)
            case "Exclusão":
                resposta_do_sistema = excluir(pendencia) 
            case "Alteração de carga horária":
                resposta_do_sistema = alterar_carga_horaria(pendencia)
            case _:
                raise ValueError("Tipo de ajuste desconhecido.")
            
        # Atualiza a pendência na API
        try:
            response = requests_session.put(f"{os.getenv("API_BASE_URL")}/api/crud/PendenciaSFR/{pendencia['id']}", json={"status": resposta_do_sistema})
            response.raise_for_status()

        except Exception as e:
            logging.error(f"Erro ao atualizar a pendência {pendencia['id']}: {str(e)}")
            logging.error(traceback.format_exc())

def incluir(driver: webdriver, pendencia: dict) -> None:
    """
    Inclui um servidor no SFR.
    """

    # 
    cpf = pendencia["servidor"]["cpf"]

    # Acessa a página
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dados do Servidor"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    send_keys(driver, (By.ID, "formulario:campoCpfServidor"), cpf)
    click(driver, (By.ID, "formulario:botaoPesquisarServidor"))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        return {"observacao": text}
    

def excluir(pendencia: dict) -> None:
    """
    Exclui um servidor do SFR.
    """

    pass


def alterar_carga_horaria(pendencia: dict) -> None:
    """
    Altera a carga horária de um servidor no SFR.
    """

    pass