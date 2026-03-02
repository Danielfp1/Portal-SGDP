import os
import logging

from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException

from app.utils.selenium_utils import iniciar_firefox, click, switch_to_frame, click_on_invisible_element, send_keys, select_option
from app.utils.expresso_utils import realizar_login


driver = None
sessao_expresso = False
sessao_mdl = False


def iniciar_bot_expresso():

    global driver
    global sessao_expresso

    # Inicia o driver se ele não estiver iniciado
    if not sessao_expresso:
        driver = iniciar_firefox()
        realizar_login(driver)
        sessao_expresso = True
    else:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/")
        except:
            driver = iniciar_firefox()

    return driver


def nav_pagamento_especial(driver: webdriver) -> bool:

    click(driver, (By.XPATH, "/html/body/app-root/app-main/div/div/div/app-dashboard/div[2]/div/div[2]/app-application-card[9]/a/div"))
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, "/html/body/div[5]/div[11]"))