# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import time

# Imports de terceiros
import pandas as pd
import numpy as np
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support.ui import Select

# Imports locais
from app.config.db import db
from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.expresso_utils import realizar_login
from app.utils.selenium_utils import click, click_on_invisible_element, get_table_data, iniciar_chrome, select_option, send_keys, switch_to_frame, alert_is_present, find

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém os logs de vínculos do banco de dados."""
    vinculos = SistemaAtualizacaoBancoLogVinculo.query.all()
    return vinculos


def _verificar_dados(dados: list):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Inicia o driver
    driver = iniciar_chrome(implicit_wait=0.25)
    realizar_login(driver)

    # Entra no RHNet
    click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

    # Muda para o frame principal
    switch_to_frame(driver, (By.NAME, "principal"))

    # Itera sobre os logs de vínculos
    for log in dados:
        logging.info(f"Verificando o vínculo {log.vinculo.vinculo} do servidor {log.vinculo.servidor.cpf}.")

        if log.mensagem == "Verificar por data de exclusão.":
            _verificar_registro_rhnet(driver, log)

        if log.mensagem == "CPF inexistente ou Usuário não pode acessar dados desse CPF":
            _verificar_registro_aposentadoria(driver, log)

    # Fecha o driver
    driver.quit()

    # Atualiza a data de última atualização
    set_ultima_atualizacao("SGDP_SISTEMA_ATUALIZACAO_BANCO_LOG_VINCULOS")


def _verificar_registro_rhnet(driver, log: SistemaAtualizacaoBancoLogVinculo) :
    """Tenta consultar o vínculo pelo RHNet."""

    # Navega até a página de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '(//*[text()="Consulta Ocorrências"])'))

    # Consulta o CPF
    send_keys(driver, (By.NAME, 'CPF'), log.vinculo.servidor.cpf)
    click(driver, (By.NAME, 'Consultar'))

    # Verifica por alerta
    if alert_is_present(driver):
        time.sleep(0.5)
        mensagem = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        log.mensagem = mensagem
        db.session.commit()
        return
    
    # Inicializa a variável
    ativo = None
    
    # Verifica se o vínculo está ativo ou desativado se possuir um único vínculo
    text = Select(find(driver, (By.NAME, "status"), exception=False)).first_selected_option.text
    ativo = True if text == 'Ativado' else 'Desativado' if text == 'Desativado' else None

    # Verifica se o vínculo foi encontrado nos vínculos ativos ou desativados se possuir múltiplos vínculos
    if ativo is None:
        try:
            select_option(driver, (By.NAME, 'status'), 'Ativado', verbose=False)
            select_option(driver, (By.NAME, 'codVinculo'), log.vinculo.vinculo, verbose=False)
            ativo = True
        except NoSuchElementException:
            try:
                select_option(driver, (By.NAME, 'status'), 'Desativado', verbose=False)
                select_option(driver, (By.NAME, 'codVinculo'), log.vinculo.vinculo, verbose=False)
                ativo = False
            except NoSuchElementException:
                log.mensagem = "Vínculo não encontrado no RHNet."
                db.session.commit()
                return

    # Remove o log se o vínculo estiver ativo
    if ativo:
        db.session.delete(log)
        db.session.commit()
        return

    # Consulta para buscar a data de término se o vínculo estiver desativado
    click(driver, (By.NAME, 'Consultar'))

    # Inicializa as variáveis
    data_exclusao = None

    # Percorre a tabela de ocorrências para buscar as datas de inclusao e exclusão
    table_data = get_table_data(driver, (By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody'))
    for table_row in table_data:

        # Captura a última data de exclusão se o vínculo estiver desativado
        if not ativo and 'Exclusao' in table_row[4]:
            data_exclusao = table_row[5]

    # Atualiza a data de término do vínculo
    log.vinculo.data_fim = datetime.strptime(data_exclusao, '%d/%m/%Y').strftime('%Y-%m-%d')

    # Remove o log
    db.session.delete(log)
    db.session.commit()


def _verificar_registro_aposentadoria(log: SistemaAtualizacaoBancoLogVinculo):
    """Tenta consultar a data de aposentadoria do vínculo."""
    pass


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_vinculos():
    """
    Função para verificar os vínculos ativos não encontrados durante a atualização do banco de dados.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    dados = _obter_dados_banco()

    logging.info("Corrigindo as inconsistências.")
    diff = _verificar_dados(dados)

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    