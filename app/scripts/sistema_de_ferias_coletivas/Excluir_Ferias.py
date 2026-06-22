# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import shutil
import logging

# Imports de terceiros
import os
import time
import sys
import pandas as pd
import numpy as np
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) 
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ThreadPoolExecutor

# Imports locais
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.config.config import create_context
from app.utils.selenium_utils import click, get_table_data, send_keys, clear, switch_to_frame, click_on_invisible_element, select_option, alert_is_present, alert_is_present, switch_to_window, find, remove_implicit_wait_for, iniciar_chrome
from app.utils.rhnet_utils import acessar_rhnet
# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def buscar_dados_ferias(driver: webdriver, cpf: str, vinculo: str) -> dict:
    """
    Busca os dados de período aquisitivo e de gozo do servidor.
    
    Args:
        driver: Instância do WebDriver.
        cpf: CPF a ser consultado.
        vinculo: Vínculo a ser consultado.

    Returns:
        dict: dicionário com os dados encontrados.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca o CPF e seleciona o vínculo
    driver.execute_script("arguments[0].click();", driver.find_elements(By.XPATH, '//*[text()="Vínculo"]')[1])
    send_keys(driver, (By.NAME, "txtCPF"), cpf)
    click(driver, (By.XPATH, "/html/body/form/table/tbody/tr[1]/td[2]/input[2]"))

    # Aguarda por alerta
    time.sleep(1)
    if alert_is_present(driver):
        text = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": text
        }]

    # Seleciona o vínculo
    remove_implicit_wait_for(driver, click, driver, (By.XPATH, f'//*[text()="{vinculo}"]/../td[1]/input'), 5, 0.25, True, True) # click(driver, (By.XPATH, f'//*[text()="{vinculo}"]/../td[1]/input'))
    click(driver, (By.NAME, 'Consultar'))

    #  Verifica os períodos
    click(driver, (By.XPATH, '//*[text()="Manter Programação de Férias"]'))
    switch_to_window(driver, 1)

    # Verifica por erro
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[contains(text(),'Nenhum período aquisitivo encontrado.')]")) > 0:

        # Retorna para a janela anterior
        driver.close()
        switch_to_window(driver, 0)

        # Retorna resposta com mensagem de erro
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": "Nenhum período aquisitivo encontrado."
        }]

    # Aguarda a tabela de períodos aquisitivos carregar
    select_option(driver, (By.XPATH, '//*[@id="frmSolicitacaoFerias:tblPeriodos_paginator_bottom"]/select'), option_value="50")
    time.sleep(1)
    while find(driver, (By.ID, "ajaxStatusPanelGeral_start")).is_displayed():
        time.sleep(1)

    # Busca os períodos aquisitivos da tabela
    tbody_aquisitivo = driver.find_element(By.ID, "frmSolicitacaoFerias:tblPeriodos_data")
    trs_aquisitivo = tbody_aquisitivo.find_elements(By.TAG_NAME, "tr")
    for tr_aquisitivo in trs_aquisitivo:

        # Extrai o período aquisitivo
        tds_aquisitivo = tr_aquisitivo.find_elements(By.TAG_NAME, "td")

        # Verifica se possui gozos
        if len(remove_implicit_wait_for(driver, tds_aquisitivo[0].find_elements, By.TAG_NAME, "div")) == 0:
            continue

        # Abre a tabela de gozo de ferias
        tds_aquisitivo[0].click()
        while len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")) == 0:
            time.sleep(0.5)

        # Extrai os dados do gozo de férias
        tabela_gozo = WebDriverWait(tr_aquisitivo, 10).until(EC.presence_of_element_located((By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")))
        trs_gozo = tabela_gozo.find_elements(By.TAG_NAME, "tr")
        for tr_gozo in trs_gozo:
            tds_gozo = tr_gozo.find_elements(By.TAG_NAME, "td")
            
            if tds_gozo[1].text == '01/07/2026' and tds_gozo[2].text == '30/07/2026':
                botoes = tds_gozo[5].find_elements(By.TAG_NAME, "button")
                if botoes:
                    botoes[1].click()
                    
                    while not find(driver, (By.ID, "frmSolicitacaoFerias:j_idt107")):
                        time.sleep(0.5)
                        
                    click(driver, (By.ID, "frmSolicitacaoFerias:j_idt107"))
                    
                    # Retorna para a janela anterior
                    driver.close()
                    switch_to_window(driver, 0)
                    
                    return "Excluido com sucesso!"
                
                
        # Fecha a tabela de gozo de férias
        tds_aquisitivo[0].click()
        while len(remove_implicit_wait_for(driver, tr_aquisitivo.find_elements, By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")) != 0:
            time.sleep(0.5)

    # Retorna para a janela anterior
    driver.close()
    switch_to_window(driver, 0)

    # Retorna os dados encontrados
    return "não excluiu"

def processar_chunk(df_chunk):

    driver = iniciar_chrome()

    try:
        realizar_login_portal_antigo_with_credentials(
            driver,
            "06343161171",
            "1072697Ass"
        )

        acessar_rhnet(driver, "qualquer coisa")

        resultados = []

        for index, row in df_chunk.iterrows():

            cpf = row["CPF"]
            vinculo = row["Vínculo"]

            dados_ferias = buscar_dados_ferias(
                driver,
                cpf,
                vinculo
            )

            resultados.append((index, dados_ferias))

        return resultados

    finally:
        driver.quit()


if __name__ == "__main__":

    # Cria o contexto do app principal apenas para buscar os registros iniciais
    app = create_context()

    with app.app_context():
        # Traz os registros do banco
        
        chunks = pd.read_excel(r"C:\Users\04252235154\Downloads\Servidores_Excluir.xlsx")

        servidores = chunks[chunks["Status"] == "não excluiu"]
        
        num_threads = 5
        lista_chunks = np.array_split(servidores, num_threads)
        resultados = []
        
        with ThreadPoolExecutor(
            max_workers=num_threads
        ) as executor:

            futures = [
                executor.submit(processar_chunk, chunk)
                for chunk in lista_chunks
            ]

            for future in futures:
                resultados.extend(future.result())
                
        # Atualiza o DataFrame principal
        for index, status in resultados:
            chunks.at[index, "Status"] = status

        # Salva apenas uma vez
        chunks.to_excel(
            r"C:\Users\04252235154\Downloads\Servidores_Excluir_Result_1.xlsx",
            index=False
        )
                    