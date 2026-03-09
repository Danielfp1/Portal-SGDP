import os
import logging
import pandas as pd
import time

from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException

from app.utils.selenium_utils import iniciar_firefox, click, switch_to_frame, click_on_invisible_element, send_keys, select_option
from app.utils.expresso_utils import realizar_login
from ....models.sistema_do_aplicacoes_expresso.Servidor_ocorrencia import Servidor_ocorrencia
from ....models.sistema_do_aplicacoes_expresso.Ocorrencia import Ocorrencia
from .base import iniciar_bot_expresso, nav_pagamento_especial

num_rubrica = ""
ocorrencia_rubrica_index = 0

def iniciar_bot_pagamentos_especiais(file, inicio_da_folha: str) -> bool:
    # Filtra os servidores que não foram realizados
    pDADO_df = pd.read_excel(file, sheet_name="pDADO", dtype=str)
    pDADO_df_filtered = pDADO_df.query("envio_rhnet == 'ENVIAR'")
    # Filtra as ocorrências que não foram inseridas
    pRH_df = pd.read_excel(file, sheet_name="pRH", dtype=str)
    pRH_df_filtered = pRH_df.query(f"status != 'REALIZADO'")

    # Inicia o navegador e loga na conta
    driver = iniciar_bot_expresso()
    # Navega para a aba de pagamentos especiais
    nav_pagamento_especial(driver)

    # Inclui todos os servidores marcados como "ENVIAR" e retorna o resultado para ser gravado no Excel
    try:
        servidor_index = 0
        qt_servidor = len(pDADO_df_filtered.index)
        while servidor_index < qt_servidor:
            servidor = pDADO_df_filtered.iloc[servidor_index].to_dict()

            servidor_ocorrencia = Servidor_ocorrencia(
                controle = servidor.get("Controle"),
                controle_2 = servidor.get("Controle2"),
                ref = servidor.get("REF"),
                vinculo = servidor.get("Vinculo"),
                cpf = servidor.get("CPF"),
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
                num_diario_oficial = servidor.get("num_DO")
            )

            pRH_df_filtered_vinculo = pRH_df.query(f"vinculo == '{servidor_ocorrencia.vinculo}'")
            qt_ocorrencias = len(pRH_df_filtered_vinculo.index)
            ocorrencia_index = 0

            while ocorrencia_index < qt_ocorrencias:
                # codigo_ocorrencia = pRH_df_filtered.iloc[ocorrencia_index, 3]
                # multiplicador = pRH_df_filtered.iloc[ocorrencia_index, 7]
                # global rubrica
                # if pRH_df_filtered.iloc[ocorrencia_index, 4] == rubrica:
                    # pRH_df_filtered.iloc[ocorrencia_index, 9] = status
                    # ocorrencia_index = ocorrencia_index + 1
                    # continue
                # num_parcelas = "1" # Sempre 1
                _ln_ocorrencia = pRH_df_filtered_vinculo.iloc[ocorrencia_index].to_dict()
                ln_ocorrencia = Ocorrencia(
                    chave = _ln_ocorrencia.get("chave"),
                    vinculo = _ln_ocorrencia.get("vinculo"),
                    cpf = _ln_ocorrencia.get("cpf"),
                    cod = _ln_ocorrencia.get("cod"),
                    rubrica = _ln_ocorrencia.get("rubrica"),
                    ano = _ln_ocorrencia.get("ano"),
                    mes = _ln_ocorrencia.get("mes"),
                    fracao = _ln_ocorrencia.get("fracao"),
                    valor_informado = _ln_ocorrencia.get("valor_informado"),
                    status = _ln_ocorrencia.get("status")
                )

                pRH_df_filtered_rubrica = pRH_df.query(f"rubrica == '{ln_ocorrencia.rubrica}'") if ln_ocorrencia.cod == "146" else None
                status = realizar_inclusoes_aposentadoria(driver=driver,
                                                          inicio_da_folha=inicio_da_folha,
                                                          servidor_ocorrencia=servidor_ocorrencia,
                                                          ocorrencia=ln_ocorrencia,
                                                          pRH_df_filtered_rubrica=pRH_df_filtered_rubrica,
                                                          num_parcelas=1)
                
                # Escreve o resultado no coluna "status"
                pRH_df_filtered.loc[pRH_df_filtered['chave'] == ln_ocorrencia.chave, 'status'] = status

                while not driver.find_elements(By.NAME, "Consultar"):
                    time.sleep(1)

                # Escreve o resultado da ocorrência no Excel
                # with pd.ExcelWriter(r"Z:\SUPGDP\SISTEMA_SGDP\aposentadoria\response_aposentados.xlsx", engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
                    # pRH_df_filtered.to_excel(excel_writer=writer, sheet_name="pRH", index=False)

                # Vai para a próxima ocorrência
                ocorrencia_index = ocorrencia_index + 1 if ln_ocorrencia.cod != "146" else ocorrencia_index + len(pRH_df_filtered_rubrica.index)
            # Marca o status na DataFrame; "SUCCESS" ou "ERROR"
            pDADO_df_filtered.iloc[servidor_index, 26] = status
            # Loopa para o próximo servidor
            servidor_index = servidor_index + 1
    except Exception as e:
        logging.error(f"Erro na inserção de dados. Erro - {e}", "error")
    finally:
        # Grava o estado final da DataFrame
        with pd.ExcelWriter(r"Z:\SUPGDP\SISTEMA_SGDP\aposentadoria\response_aposentados.xlsx", engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
            pDADO_df_filtered.to_excel(excel_writer=writer, sheet_name="pDADO", index=False)

        
def realizar_inclusoes_aposentadoria(driver,
                                     inicio_da_folha,
                                     servidor_ocorrencia,
                                     ocorrencia,
                                     pRH_df_filtered_rubrica,
                                     num_parcelas,
                                     numerador_fracao = None, 
                                     denominador_fracao = None,
                                     percentual = None, 
                                     num_processo = None, 
                                     tipo_ordem = None,
                                     codigo_diario_oficial = 52):
    # valor_parcela=servidor_ocorrencia.ferias_indenizadas_valor
    # num_diario_oficial=servidor_ocorrencia.num_diario_oficial
    # dt_diario_oficial=servidor_ocorrencia.dtdo
   
    try:
        # Seleciona o tipo de ocorrência a fazer ||| Código Ocorrência
        selecionar_ocorrencia(driver, ocorrencia.cod)
        # Preenche os dados genéricos; comum entre todos os pagamentos || Código Ocorrência; Data Ínicio Folha; Data Término Pagamento
        """
        Idêntico para -> 909, 1007, 1067, 1068, 1271
        Data Término não modificável -> 613, 510, 404
        Não modifica nenhum e adiciona Número de parcelas -> 146
        """
        preencher_vinculo_datas(driver, servidor_ocorrencia.cpf, servidor_ocorrencia.vinculo, ocorrencia.cod, inicio_da_folha, "02032026", num_parcelas)
        # Preenche os dados do diploma legal || 52; Número do Diário Oficial
        """
        Idêntico para todos os códigos de ocorrências
        """
        preencher_diploma_legal(driver, codigo_diario_oficial, servidor_ocorrencia.num_diario_oficial, servidor_ocorrencia.dtdo)
        # Preenche os dados Informações
        """
        510, 404, 1068
        """
        if ocorrencia.cod in ("510", "404", "1068"):
            preencher_informacoes(driver, numerador_fracao, denominador_fracao, percentual, ocorrencia.fracao)
        # Preenche os dados Rubrica (Valor da Parcela 1/3 Férias Indenizadas)
        """"
        613
        """
        if ocorrencia.cod == "613":
            preencher_rubrica_valor_parcela(driver, ocorrencia.valor_parcela)
        # Preenche os dados dos valores Mensais das Devoluções
        """
        146
        """
        if ocorrencia.cod == "146":
            preencher_valores_mensais(driver, pRH_df_filtered_rubrica)
        # Preenche os dados Decisão Judicial
        """
        1007
        """
        # if ocorrencia.cod == 1007:
            # preencher_decisao_judicial(driver, num_processo, tipo_ordem)
    
        # Preenche o campo de "Histórico" || obs
        preencher_historico(driver, servidor_ocorrencia.obs)
        # Marca como concluído no Excel
            # pDADO_df_filtered.iloc[servidor_index, 26] = status
        

        return "INSERIDO"
    except Exception as e:
        logging.error(f"Erro na realização de inclusões de aposentadoria. Erro - {e}")
        return "ERROR"


def selecionar_ocorrencia(driver: webdriver, codigo_ocorrencia) -> bool:
    #       Ocorrências
    # 909 -> retirar ali ############### Pronto
    # 1271 -> retirar aprimoramento #### Pronto
    # 510 -> 13 ######################## Informações - check
    # 404 -> Férias indenizadas ######## Informações - check
    # 613 -> FI_VI ##################### Valor parcela - check
    # 146 -> adic férias ############### Rubrica & Valores Mensais das devoluções
    # = = = = = =
    # Devoluções:
        # 879 -> Checar com ela; ausente registro
        # 1041 -> Checar com ela; ausente registro
        # 1068 -> gee ################## Informações - check
        # 1067 -> grat ################# Pronto
        # 0997 -> 997 ################## Pronto
        # 1007 -> aprim ################ Decisão Judicial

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


def preencher_vinculo_datas(driver: webdriver, cpf, vinculo, codigo_ocorrencia, inicio_da_folha, termino_pagamento, numero_parcelas) -> bool:
    """
    Preenche o vínculo e as datas "Data de Início Pagamento" e "Data de Término Pagamento" na página. Preenche o "Número de Parcelas". Utilizado por todos os códigos.

    Args:
        driver (WebDriver): Instância do WebDriver.
        codigo_diploma (int): Código do Diploma Legal.
        numero_diario_oficial (str): Número do Diário Oficial.
        data_publicacao_diario (str): Data de publicação do Diário Oficial.

    Returns:
        bool: Indica se a seção foi preenchida com sucesso.
    """
    # Website auto formata, enviar formatado duplica o formato e quebra o cpf_serv
    send_keys(driver, (By.NAME, "CPF"), cpf, check_value=False)
    click(driver, (By.NAME, "Consultar"))
    select_option(driver, (By.NAME, "codVinculo"), option_value=vinculo)

    # Idêntico para -> 909, 1007, 1067, 1068, 1271
    # Data Término não modificável -> 613, 510, 404, 146
    # Não modifica nenhum e adiciona Número de parcelas -> 146
    if codigo_ocorrencia != "146":
        send_keys(driver, (By.NAME, "diaInicioPagamento"), f"{inicio_da_folha[0:2]}")
        send_keys(driver, (By.NAME, "mesInicioPagamento"), f"{inicio_da_folha[2:4]}")
        send_keys(driver, (By.NAME, "anoInicioPagamento"), f"{inicio_da_folha[4:]}")

        # 909 e 1271 ficam com a "Data de Término Pagamento" em brano
        if codigo_ocorrencia not in ("146", "404", "510", "613", "909", "1271"):
            send_keys(driver, (By.NAME, "diaFimPagamento"), f"{termino_pagamento[0:2]}")
            send_keys(driver, (By.NAME, "mesFimPagamento"), f"{termino_pagamento[2:4]}")
            send_keys(driver, (By.NAME, "anoFimPagamento"), f"{termino_pagamento[4:]}")
    else:
        send_keys(driver, (By.NAME, "numrParcelas"), str(numero_parcelas))


def preencher_diploma_legal(driver: webdriver, codigo_diploma, numero_diario_oficial, data_publicacao_diario) -> bool:
    """
    Preenche a seção "Diploma Legal" na página. Utilizado por todos os códigos.

    Args:
        driver (WebDriver): Instância do WebDriver.
        codigo_diploma (int): Código do Diploma Legal.
        numero_diario_oficial (str): Número do Diário Oficial.
        data_publicacao_diario (str): Data de publicação do Diário Oficial.

    Returns:
        bool: Indica se a seção foi preenchida com sucesso.
    """
    _codigo_diploma = str(codigo_diploma)

    click(driver, (By.XPATH, "/html/body/form/center/table[2]/tbody/tr[2]/td[2]/input[2]"))
    # Salva o contexto atual
    janela_original = driver.current_window_handle
    # Muda para o pop-up
    for _ in driver.window_handles:
        if _ != janela_original:
            driver.switch_to.window(_)
            break

    send_keys(driver, (By.NAME, "filtroGridRh"), _codigo_diploma)
    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='codg_{_codigo_diploma}']"))
    click(driver, (By.XPATH, "//input[@class='botao' and @value='ok']"))

    driver.switch_to.window(janela_original)
    switch_to_frame(driver, (By.NAME, "principal"))

    send_keys(driver, (By.NAME, "numDiplomaLegal"), str(numero_diario_oficial))
    send_keys(driver, (By.NAME, "diaDL"), data_publicacao_diario[8:10])
    send_keys(driver, (By.NAME, "mesDL"), data_publicacao_diario[5:7])
    send_keys(driver, (By.NAME, "anoDL"), data_publicacao_diario[0:4])


def preencher_informacoes(driver, numerador_fracao = None, denominador_fracao = None, percentual = None, multiplicador = None) -> bool:
    """
    Preenche a seção "Informações" na página. Utilizado pelo 510, 404, 1068.

    Args:
        driver (WebDriver): Instância do WebDriver.
        numerador_fracao (str): Numerador Fração. Tenta preencher apenas se um valor for passado.
        denominador_fracao (str): Denominador Fração. Tenta preencher apenas se um valor for passado.
        percentual (str): Percentual. Tenta preencher apenas se um valor for passado.
        multiplicador (str): Multiplicador. Tenta preencher apenas se um valor for passado.

    Returns:
        bool: Indica se a seção foi preenchida com sucesso.
    """
    if numerador_fracao is not None: send_keys(driver, (By.NAME, "txtNumeradorFracao"), str(numerador_fracao))
    if denominador_fracao is not None: send_keys(driver, (By.NAME, "txtDenominadorFracao"), str(denominador_fracao))
    if percentual is not None: send_keys(driver, (By.NAME, "txtPercentual"), str(percentual))
    multiplicador = f"{float(multiplicador):.4f}".replace(".", ",")
    if multiplicador is not None: send_keys(driver, (By.NAME, "txtMultiplicador"), multiplicador)


def preencher_rubrica_valor_parcela(driver: webdriver, valor_parcela: str) -> bool:
    """
    Preenche a seção "Rubrica" na página, Valor da Parcela. Utilizado pelo 613.

    Args:
        driver (WebDriver): Instância do WebDriver.
        valor_parcela (str): Valor da Parcela.

    Returns:
        bool: Indica se a seção foi preenchida com sucesso.
    """
    send_keys(driver, (By.NAME, "txtValorInformadoRubrica"), str(valor_parcela), clear_field=False)


def preencher_decisao_judicial(driver: webdriver, numero_processo: str, tipo_ordem: str) -> bool:
    """
    Preenche a seção "Decisão Judicial" na página. Utilizado pelo 1007.

    Args:
        driver (WebDriver): Instância do WebDriver.
        numero_processo (str): Número do processo.
        tipo_ordem (srt): Tipo da Ordem Judicial ("Definifitva" ou "Provisória")

    Returns:
        bool: Indica se a seção foi preenchida com sucesso.
    """
    send_keys(driver, (By.NAME, "numProcesso"), numero_processo)
    if (tipo_ordem == "Definitiva"):
        select_option(driver, (By.NAME, "tpOrdemJudicial"), option_value="D")
    if (tipo_ordem == "Provisória"):
        select_option(driver, (By.NAME, "tpOrdemJudicial"), option_value="P")


def preencher_valores_mensais(driver, pRH_df_filtered_rubrica):
    rubrica_index = 0
    qt_rubricas = len(pRH_df_filtered_rubrica.index)
    cod_rubrica = pRH_df_filtered_rubrica.iloc[0, 4]

    # while rubrica_index < qt_rubricas:
        # _ln_ocorrencia = pRH_df_filtered_rubrica.iloc[rubrica_index].to_dict()
        # ln_ocorrencia = Ocorrencia(
            # chave = _ln_ocorrencia.get("chave"),
            # vinculo = _ln_ocorrencia.get("vinculo"),
            # cpf = _ln_ocorrencia.get("cpf"),
            # cod = _ln_ocorrencia.get("cod"),
            # rubrica = _ln_ocorrencia.get("rubrica"),
            # ano = _ln_ocorrencia.get("ano"),
            # mes = _ln_ocorrencia.get("mes"),
            # fracao = _ln_ocorrencia.get("fracao"),
            # valor_informado = _ln_ocorrencia.get("valor_informado"),
            # status = _ln_ocorrencia.get("status")
        # )

    driver.execute_script("""
    document.Navegacao.proximoFoco.value='txtValorInformadoRubrica';
    chamaRubrica();
    """)
    # Salva o contexto atual
    janela_original = driver.current_window_handle
    # Muda para o pop-up
    for _ in driver.window_handles:
        if _ != janela_original:
            driver.switch_to.window(_)
            break
    send_keys(driver, (By.NAME, "filtroGridRh"), cod_rubrica)
    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{cod_rubrica}']"))
    click(driver, (By.XPATH, "/html/body/form/center[2]/input[1]"))
    driver.switch_to.window(janela_original)
    switch_to_frame(driver, (By.NAME, "principal"))

    valor_total = 0.00
    while rubrica_index < qt_rubricas:
        try:
            ln_ocorrencia = pRH_df_filtered_rubrica.iloc[rubrica_index].to_dict()
            ocorrencia = Ocorrencia(
                chave = ln_ocorrencia.get("chave"),
                vinculo = ln_ocorrencia.get("vinculo"),
                cpf = ln_ocorrencia.get("cpf"),
                cod = ln_ocorrencia.get("cod"),
                rubrica = ln_ocorrencia.get("rubrica"),
                ano = ln_ocorrencia.get("ano"),
                mes = ln_ocorrencia.get("mes"),
                fracao = ln_ocorrencia.get("fracao"),
                valor_informado = ln_ocorrencia.get("valor_informado"),
                status = ln_ocorrencia.get("status")
            )

            send_keys(driver, (By.NAME, "txtMesCompetencia"), ocorrencia.mes)
            send_keys(driver, (By.NAME, "txtAnoCompetencia"), ocorrencia.ano)
            # replace(".", ",")
            send_keys(driver, (By.NAME, "txtValorCompetencia"), ocorrencia.valor_informado, check_value=False)
            click(driver, (By.XPATH, "/html/body/form/center/table[4]/tbody/tr[4]/td/table/tbody/tr/td/center/input[1]"))
            valor_total = valor_total + float(ocorrencia.valor_informado)

            rubrica_index = rubrica_index + 1
        except Exception as e:
            logging.error(f"Erro na inserção de valor mensal. Erro - {e}", "error")
            rubrica_index = rubrica_index + 1
            raise Exception(f"Erro no preenchimento de valores de cada mês da rubrica - {cod_rubrica}")

    valor_total = str(valor_total)[:-3]+","+str(valor_total)[-2:]
    # Precisa enviar duas vezes ou retorna StaleElementReference
    valor_total_input = driver.find_element(By.NAME, "txtValorInformadoRubrica")
    valor_total_input.click()
    send_keys(driver, (By.NAME, "txtValorInformadoRubrica"), valor_total, clear_field=False)

                
def preencher_historico(driver: webdriver, historico_obs: str) -> bool:
    """
    Preenche o campo "Histórico" na página. Utilizado por todos os códigos.

    Args:
        driver (WebDriver): Instância do WebDriver.
        historico_obs (str): Histórico a ser adicionado ao servidor (Obervação no pDADOS)

    Returns:
        bool: Indica se o campo foi preenchido com sucesso.
    """
    # Alguns códigos de ocorrências dão reload na página na primeira interação, resultando em StaleElementReferenceException
    # O click consome o reload para evitar o erro de ser gerado no send_keys
    send_keys(driver, (By.NAME, "historico"), "")
    send_keys(driver, (By.NAME, "historico"), historico_obs)