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

    nav_pagamento_especial(driver)
    #######################################################################
    envio_rhnet = "erro"
    incluir_ocorrencias_especiais(driver, envio_rhnet)



def nav_pagamento_especial(driver: webdriver) -> bool:

    click(driver, (By.XPATH, "/html/body/app-root/app-main/div/div/div/app-dashboard/div[2]/div/div[2]/app-application-card[9]/a/div"))
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, "/html/body/div[5]/div[11]"))



def incluir_ocorrencias_especiais(driver: webdriver, envio_rhnet: str) -> bool:

    try:
        # Nota: Descobrir como vai estar preenchido na tabela
        if (envio_rhnet == "enviar" | envio_rhnet == "erro"):
            #######################################################################
            codigo_ocorrencia = "1271"
            cpf_serv = os.getenv("USUARIO_EXPRESSO")
            # cpf_serv deve ser sem formatação; website auto formata
            selecionar_ocorrencia(driver, codigo_ocorrencia, cpf_serv)
            #######################################################################
            status_vinculo = "S"
            vinculo = "636136"
            pagamento_inicio_dia = "25"
            pagamento_inicio_mes = "12"
            pagamento_inicio_ano = "2025"
            pagamento_fim_dia = "10"
            pagamento_fim_mes = "01"
            pagamento_fim_ano = "2026"
            preencher_campos_genericos(driver, status_vinculo, vinculo, pagamento_inicio_dia, pagamento_inicio_mes,\
                                    pagamento_inicio_ano, pagamento_fim_dia, pagamento_fim_mes, pagamento_fim_ano)
            #######################################################################
            codigo_diploma = "35"
            num_diploma = "1042"
            dt_diploma_dia = "25"
            dt_diploma_mes = "12"
            dt_diploma_ano = "2025"
            publ_diploma_dia = "10"
            publ_diploma_mes = "01"
            publ_diploma_ano = "2026"
            preencher_diploma_legal(driver, codigo_diploma, num_diploma, dt_diploma_dia, dt_diploma_mes, dt_diploma_ano,\
                                    publ_diploma_dia, publ_diploma_mes, publ_diploma_ano)
            #######################################################################
        else:
            raise AttributeError("campo \"envio_rhnet\" não marcado como {{erro}} | {{enviar}}")

    except (NoSuchElementException, AttributeError) as e:
            logging.error(f"Erro ao tentar incluir ocorrencias especiais, {e}")
            envio_rhnet = "erro"



def selecionar_ocorrencia(driver: webdriver, codigo_ocorrencia, cpf_serv) -> bool:
    #       Ocorrências
    # 909 -> retirar ali
    # 1271 -> retirar aprimoramento
    # 510 -> 13
    # 404 -> Férias indenizadas
    # 613 -> FI_VI
    # 196 -> adic férias
    # = = = = = =
    # Devoluções:
        # 879 -> alim
        # 1041 -> gdpi
        # 1068 -> gee
        # 1067 -> grat
        # 0997 -> reanp
        # 1007 -> aprim

    click(driver, (By.XPATH, "/html/body/form/center/table/tbody/tr[1]/td[2]/input[2]"))
    # Salva o contexto atual
    janela_original = driver.current_window_handle
    # Muda para o pop-up
    for _ in driver.window_handles:
        if _ != janela_original:
            driver.switch_to.window(_)
            break

    # Seleciona a ocorrência no pop-up
    # codigo_ocorrencia = str(codigo_ocorrencia)
    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{codigo_ocorrencia}']"))
    click(driver, (By.XPATH, "/html/body/form/center/input"))

    driver.switch_to.window(janela_original)
    switch_to_frame(driver, (By.NAME, "principal"))
    # Website auto formata, enviar formatado duplica o formato e quebra o cpf_serv
    send_keys(driver, (By.NAME, "CPF"), cpf_serv, check_value=False)
    click(driver, (By.NAME, "Consultar"))




def preencher_campos_genericos(driver: webdriver, status_vinculo, vinculo, pagamento_inicio_dia, pagamento_inicio_mes,\
                               pagamento_inicio_ano, pagamento_fim_dia, pagamento_fim_mes, pagamento_fim_ano) -> bool:
    # Status do Vínculo = status_vinculo = "S" (ativo) | "N" (Desativado)
    status_vinculo = "S"
    # Vínculo(s): vinculo = "000000"
    vinculo = "636136"
    # Data de início Pagamento
    pagamento_inicio_dia = "25"
    pagamento_inicio_mes = "12"
    pagamento_inicio_ano = "2025"
    # Data de Término Pagamento
    pagamento_fim_dia = "10"
    pagamento_fim_mes = "01"
    pagamento_fim_ano = "2026"

    select_option(driver, (By.NAME, "txtStatusVinculo"), option_value=status_vinculo)
    select_option(driver, (By.NAME, "codVinculo"), option_value=vinculo)
    send_keys(driver, (By.NAME, "diaInicioPagamento"), f"{pagamento_inicio_dia}")
    send_keys(driver, (By.NAME, "mesInicioPagamento"), f"{pagamento_inicio_mes}")
    send_keys(driver, (By.NAME, "anoInicioPagamento"), f"{pagamento_inicio_ano}")
    send_keys(driver, (By.NAME, "diaFimPagamento"), f"{pagamento_fim_dia}")
    send_keys(driver, (By.NAME, "mesFimPagamento"), f"{pagamento_fim_mes}")
    send_keys(driver, (By.NAME, "anoFimPagamento"), f"{pagamento_fim_ano}")



def preencher_diploma_legal(driver: webdriver, codigo_diploma, num_diploma, dt_diploma_dia, dt_diploma_mes, dt_diploma_ano, publ_diploma_dia, publ_diploma_mes, publ_diploma_ano) -> bool:
    click(driver, (By.XPATH, "/html/body/form/center/table[2]/tbody/tr[2]/td[2]/input[2]"))
    # Salva o contexto atual
    janela_original = driver.current_window_handle
    # Muda para o pop-up
    for _ in driver.window_handles:
        if _ != janela_original:
            driver.switch_to.window(_)
            break

    send_keys(driver, (By.NAME, "filtroGridRh"), codigo_diploma)
    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='codg_{codigo_diploma}']"))
    click(driver, (By.XPATH, "//input[@class='botao' and @value='ok']"))

    driver.switch_to.window(janela_original)
    switch_to_frame(driver, (By.NAME, "principal"))

    send_keys(driver, (By.NAME, "numDiplomaLegal", num_diploma))
    send_keys(driver, (By.NAME, "diaDL"), dt_diploma_dia)
    send_keys(driver, (By.NAME, "mesDL"), dt_diploma_mes)
    send_keys(driver, (By.NAME, "anoDL"), dt_diploma_ano)
    send_keys(driver, (By.NAME, "diaPubl", publ_diploma_dia))
    send_keys(driver, (By.NAME, "mesPubl", publ_diploma_mes))
    send_keys(driver, (By.NAME, "anoPubl", publ_diploma_ano))