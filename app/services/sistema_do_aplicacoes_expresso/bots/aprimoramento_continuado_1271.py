import os
import logging
import pandas as pd

from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException

from app.utils.selenium_utils import iniciar_firefox, click, switch_to_frame, click_on_invisible_element, send_keys, select_option
from app.utils.expresso_utils import realizar_login
from ....models.sistema_do_aplicacoes_expresso.Servidor_ocorrencia import Servidor_ocorrencia
from .base import iniciar_bot_expresso, nav_pagamento_especial

def iniciar_bot_pagamento_especial(excel_file) -> bool:
    pDado = pd.read_excel(excel_file, "pDADO")

    servidor = pDado.iloc[0].to_dict()
    servidor_ocorrencia = Servidor_ocorrencia(
        controle = servidor.get("Controle"),
        controle_2 = servidor.get("Controle2"),
        ref = servidor.get("REF"),
        vinculo = int(servidor.get("Vinculo")),
        cpf = int(servidor.get("CPF")),
        cpf_ponto = servidor.get("CPFponto"),
        servidor = servidor.get("Servidor"),
        cargo = servidor.get("Cargo"),
        dt_admissao = servidor.get("DtAdmissao"),
        dtdo = servidor.get("DtDO"),
        dt_ocorrencia = servidor.get("DtOcorrencia"),
        ferias = servidor.get("FERIAS INDENIZADAS"),
        acerto_13 = servidor.get("13Acerto"),
        ferias_indenizadas_avos = servidor.get("1/3 Férias Indenizadas - VI - Avos"),
        ferias_indenizadas_valor = servidor.get("1/3 Férias Indenizadas - VI - Valor"),
        bonus = servidor.get("Bonus"),
        bonus_perc = servidor.get("BonusPerc"),
        envio_goiasprev = servidor.get("Envio GoiasPrev"),
        goiasprev_folha = servidor.get("GoiasPrev Folha"),
        obs = servidor.get("Obs"),
        id_sql_servidor = servidor.get("idsqlServidor"),
        id_sql_vinculo = servidor.get("idsqlVinculo"),
        grupo_cargo = servidor.get("GrupoCargo"),
        ano = servidor.get("ANO"),
        mes = servidor.get("MÊS"),
        historico_rhnet = servidor.get("historico_rhnet"),
        envio_rhnet = servidor.get("envio_rhnet"),
        envio_data = servidor.get("envio_rehnet_data"),
    )

    # Inicia o navegador e loga na conta
    driver = iniciar_bot_expresso()
    # Navega para a aba de pagamentos especiais
    nav_pagamento_especial(driver)
    # Seleciona o tipo de ocorrência a fazer ||| Código Ocorrência
    selecionar_ocorrencia(driver, 1271, servidor_ocorrencia.cpf)
    # Preenche os dados genéricos; comum entre todos os pagamentos || Código Ocorrência; Data Ínicio Folha; Data Término Pagamento
    preencher_vinculo_datas(driver, servidor_ocorrencia.vinculo, 1271, "02032026", "02032026")
    # Preenche os dados do diploma legal || 52; Número do Diário Oficial
    preencher_diploma_legal(driver, 52, 10748, "01032026")

        

def selecionar_ocorrencia(driver: webdriver, codigo_ocorrencia, cpf) -> bool:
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
    send_keys(driver, (By.NAME, "CPF"), cpf, check_value=False)
    click(driver, (By.NAME, "Consultar"))




def preencher_vinculo_datas(driver: webdriver, vinculo, codigo_ocorrencia, inicio_da_folha, termino_pagamento) -> bool:
    select_option(driver, (By.NAME, "codVinculo"), option_value=vinculo)

    send_keys(driver, (By.NAME, "diaInicioPagamento"), f"{inicio_da_folha[0:2]}")
    send_keys(driver, (By.NAME, "mesInicioPagamento"), f"{inicio_da_folha[2:4]}")
    send_keys(driver, (By.NAME, "anoInicioPagamento"), f"{inicio_da_folha[4:]}")

    if codigo_ocorrencia != 1271 and codigo_ocorrencia != 909:
        send_keys(driver, (By.NAME, "diaFimPagamento"), f"{termino_pagamento[0:2]}")
        send_keys(driver, (By.NAME, "mesFimPagamento"), f"{termino_pagamento[2:4]}")
        send_keys(driver, (By.NAME, "anoFimPagamento"), f"{termino_pagamento[4:]}")



def preencher_diploma_legal(driver: webdriver, codigo_diploma, numero_diario_oficial, data_publicacao_diario):
    _codigo_diploma = str(codigo_diploma)

    click(driver, (By.XPATH, "/html/body/form/center/table[2]/tbody/tr[2]/td[2]/input[2]"))
    # Salva o contexto atual
    janela_original = driver.current_window_handle
    # Muda para o pop-up
    for _ in driver.window_handles:
        if _ != janela_original:
            driver.switch_to.window(_)
            break

    send_keys(driver, (By.NAME, "filtroGridRh"), codigo_diploma, check_value=False)
    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='codg_{_codigo_diploma}']"))
    click(driver, (By.XPATH, "//input[@class='botao' and @value='ok']"))

    driver.switch_to.window(janela_original)
    switch_to_frame(driver, (By.NAME, "principal"))

    send_keys(driver, (By.NAME, "numDiplomaLegal", numero_diario_oficial))
    send_keys(driver, (By.NAME, "diaDL"), data_publicacao_diario[0:2])
    send_keys(driver, (By.NAME, "mesDL"), data_publicacao_diario[2:4])
    send_keys(driver, (By.NAME, "anoDL"), data_publicacao_diario[4:])