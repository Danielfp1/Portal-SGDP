# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões


# Imports de terceiros
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.config.socketio import socketio
from app.utils.exceptions import ErroTirarPrintContracheque
from app.utils.selenium_utils import click, get_table_data, send_keys, clear, switch_to_frame, click_on_invisible_element, select_option, alert_is_present, alert_is_present, switch_to_window, find, remove_implicit_wait_for, get_selected_option

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def acessar_sfr(driver: webdriver.Chrome, portal: str = "Expresso"):
    """
    Acessa o sistema SFR com uma instância do WebDriver já logada.
    """
    try:

        # Acessa a página do expresso
        driver.get("https://aplicacoes.expresso.go.gov.br/") if portal == "Expresso" else driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

        # Entra no sistema SFR
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="SFR"]'))
    
    except Exception as e:
        raise Exception(f"Erro ao acessar o SFR: {str(e)}")


def buscar_dados_sfr(driver: webdriver, cpf: str, exception: bool = True):
    """
    Retorna um dicionário com os dados do servidor no SFR.
    """

    try:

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

        # Dados da página
        situacao_funcional_element = get_selected_option(driver, (By.NAME, "formulario:j_id20"))
        situacao_funcional = situacao_funcional_element.text if situacao_funcional_element else None

        regime_element = get_selected_option(driver, (By.ID, "formulario:regime"))
        regime = regime_element.text if regime_element else None
        
        tipo_element = get_selected_option(driver, (By.NAME, "formulario:tipo"))
        tipo = tipo_element.text if tipo_element else None

        ch_diaria = driver.find_element(By.ID, "formulario:cargaHorariaDiaria").get_attribute('value')
        ch_semanal = driver.find_element(By.ID, "formulario:cargaHorariaSemanal").get_attribute('value')
        dispensa_de_ponto = driver.find_element(By.ID, "formulario:j_id95").get_attribute('value')

        nivel_de_acesso_element = get_selected_option(driver, (By.NAME, "formulario:j_id87"))
        nivel_de_acesso = nivel_de_acesso_element.text if nivel_de_acesso_element else None

        perfil_para_ocorrencia_element = get_selected_option(driver, (By.NAME, "formulario:j_id91"))
        perfil_para_ocorrencia = perfil_para_ocorrencia_element.text if perfil_para_ocorrencia_element else None

        cargos_data = get_table_data(driver, (By.ID, "formulario:tabelaServidorPessoa:tbody_element"))
        cargos_formatted = [{"cargo": cargo[0], "inicio": cargo[1], "termino": cargo[2]} for cargo in cargos_data] if cargos_data != [['']] else None

        lotacoes_data = get_table_data(driver, (By.ID, "formulario:tabelaServidorUnidade:tbody_element"))
        lotacoes_formatted = [{"orgao": lotacao[0], "unidade": lotacao[1], "inicio": lotacao[2], "termino": lotacao[3]} for lotacao in lotacoes_data] if lotacoes_data != [['']] else None

        tabelas_data = get_table_data(driver, (By.ID, "formulario:gridTabela:tbody_element"))
        tabelas_formatted = [{"codigo": tabela[0], "tabela": tabela[1], "valida_a_partir_de": tabela[2]} for tabela in tabelas_data] if tabelas_data != [['']] else None

        try:
            maquinas = driver.execute_script("""
                return Array.from(arguments[0].querySelectorAll('tr'))
                    .filter(row => {
                        const checkbox = row.querySelector('input[type="checkbox"]');
                        return checkbox && checkbox.checked;
                    })
                    .map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))
                    .flat();
            """, driver.find_element(By.ID, "formulario:tabelaLocaisRegistro:tbody_element"))
        except NoSuchElementException:
            maquinas = []

        # Limpa antes de continuar a busca
        click_on_invisible_element(driver, (By.ID, "formulario:botaoLimpar"))
        return {
            "situacao_funcional": situacao_funcional,
            "regime": regime,
            "tipo": tipo,
            "cargos": cargos_formatted,
            "lotacoes": lotacoes_formatted,
            "ch_diaria": ch_diaria,
            "ch_semanal": ch_semanal,
            "dispensa_de_ponto": dispensa_de_ponto,
            "nivel_de_acesso": nivel_de_acesso,
            "perfil_para_ocorrencia": perfil_para_ocorrencia,
            "maquinas": maquinas,
            "tabelas": tabelas_formatted
        }
    
    except Exception as e:

        if exception:
            raise Exception(f"Erro ao buscar dados do CPF {cpf}: {str(e)}")
        
        return []

