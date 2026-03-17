import os
import logging
import pandas as pd
import time
import datetime
from calendar import monthrange

from selenium.webdriver.common.by import By
from selenium import webdriver

from app.utils.selenium_utils import click, switch_to_frame, click_on_invisible_element, send_keys, select_option, alert_is_present, iniciar_chrome
from app.utils.expresso_utils import realizar_login
from ....models.sistema_do_aplicacoes_expresso.Servidor_ocorrencia import Servidor_ocorrencia
from ....models.sistema_do_aplicacoes_expresso.Ocorrencia import Ocorrencia

num_rubrica = ""
ocorrencia_rubrica_index = 0
driver = None
sessao_expresso = False
sessao_mdl = False

def iniciar_bot_expresso():

    global driver
    global sessao_expresso

    # Inicia o driver se ele não estiver iniciado
    if not sessao_expresso:
        driver = iniciar_chrome()
        realizar_login(driver)
        sessao_expresso = True
    else:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/")
        except:
            driver = iniciar_chrome()

    return driver



def iniciar_bot_pagamentos_especiais(file, inicio_da_folha: str) -> bool:
    # Filtra os servidores que não foram realizados
    pDADO_df = pd.read_excel(file, sheet_name="pDADO", dtype=str)
    pDADO_df_filtered = pDADO_df.query("envio_rhnet == 'ENVIAR'")
    # Filtra as ocorrências que não foram inseridas
    pRH_df = pd.read_excel(file, sheet_name="pRH", dtype=str)
    pRH_df_filtered = pRH_df.query(f"status != 'ok'")

    # Inicia o navegador e loga na conta
    driver = iniciar_bot_expresso()
    # Navega para a aba de pagamentos especiais
    click(driver, (By.XPATH, "/html/body/app-root/app-main/div/div/div/app-dashboard/div[2]/div/div[2]/app-application-card[10]/a"))
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, "/html/body/div[5]/div[11]"))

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
                obs = servidor.get("Obs_rhnet"),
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

            pRH_df_filtered_vinculo = pRH_df_filtered.query(f"vinculo == '{servidor_ocorrencia.vinculo}'")
            qt_ocorrencias = len(pRH_df_filtered_vinculo.index)
            ocorrencia_index = 0
            erros_ocorrencias = 0

            while ocorrencia_index < qt_ocorrencias:
                try:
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

                    pRH_df_filtered_rubrica = pRH_df_filtered_vinculo.query(f"rubrica == '{ln_ocorrencia.rubrica}'") if ln_ocorrencia.cod == "146" else None
                    status = realizar_inclusoes_aposentadoria(
                        driver=driver,
                        inicio_da_folha=inicio_da_folha,
                        servidor_ocorrencia=servidor_ocorrencia,
                        ocorrencia=ln_ocorrencia,
                        pRH_df_filtered_rubrica=pRH_df_filtered_rubrica
                    )
                except Exception as e:
                    logging.error(f"Erro na inserção de dados. Erro - {e}", "error")
                    erros_ocorrencias = erros_ocorrencias + 1
                finally:
                    # driver.get("https://aplicacoes.expresso.go.gov.br/")
                    # click(driver, (By.XPATH, "/html/body/app-root/app-main/div/div/div/app-dashboard/div[2]/div/div[2]/app-application-card[10]/a"))
                    driver.get("https://aplicacoes.expresso.go.gov.br/")
                    click(driver, (By.XPATH, "/html/body/app-root/app-main/div/div/div/app-dashboard/div[2]/div/div[2]/app-application-card[10]/a"))
                    switch_to_frame(driver, (By.NAME, "principal"))
                    click_on_invisible_element(driver, (By.XPATH, "/html/body/div[5]/div[11]"))
                    # Vai para a próxima ocorrência, de código diferente à anterior
                    ocorrencia_index = ocorrencia_index + 1 if ln_ocorrencia.cod != "146" else ocorrencia_index + len(pRH_df_filtered_rubrica.index)
                    # Escreve o status da ocorrência na coluna "status"; e quando foi escrito
                    pRH_df_filtered.loc[pRH_df_filtered['chave'] == ln_ocorrencia.chave, 'status'] = status
                    pRH_df_filtered.loc[pRH_df_filtered['chave'] == ln_ocorrencia.chave, 9] = datetime.datetime.now()
                    # Grava o estado final da DataFrame pRH
                    with pd.ExcelWriter(r"Z:\SUPGDP\SISTEMA_SGDP\aposentadoria\response_aposentados.xlsx", engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
                        pRH_df_filtered.to_excel(excel_writer=writer, sheet_name="pRH", index=False)
            # Escreve o status do servidor na coluna "envio_rhnet"; e quando foi escrito
            status_servidor = status if erros_ocorrencias == 0 else f"Houve {erros_ocorrencias} erros em inserções de ocorrências para o servidor."
            pDADO_df_filtered.iloc[servidor_index, 26] = status_servidor
            pDADO_df_filtered.iloc[servidor_index, 27] = datetime.datetime.now()
            # Loopa para o próximo servidor
            servidor_index = servidor_index + 1
    except Exception as e:
        logging.error(f"Erro na inserção de dados. Erro - {e}", "error")
        status_servidor = "Erro na execução fora das ocorrências."
    finally:
        # Grava o estado final da DataFrame pDADO
        with pd.ExcelWriter(r"Z:\SUPGDP\SISTEMA_SGDP\aposentadoria\response_aposentados.xlsx", engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
            pDADO_df_filtered.to_excel(excel_writer=writer, sheet_name="pDADO", index=False)

        
def realizar_inclusoes_aposentadoria(driver: webdriver, inicio_da_folha: str, servidor_ocorrencia: str, ocorrencia: str, pRH_df_filtered_rubrica: str, numerador_fracao: str = None, denominador_fracao: str = None, num_parcelas: str = None, percentual: str = None, num_processo: str = None, tipo_ordem: str = None, cod_diploma_legal: str = None) -> str:
    """
    Realiza uma inclusão de um pagamento de aposentadoria.

    Args:
        driver (WebDriver): Instância do WebDriver.
        inicio_da_folha (str): Data de ínicio da folha de pagamento. A data deve vir formatada em YYYY-MM-DD.
        servidor_ocorrencia (Servidor_ocorrencia): Dados presentes na tabela "pDADO" da planilha Excel.
        ocorrencia (Ocorrencia): Linha de dados da ocorrência a ser inserida. Dados presentes na tabela "pRH" da planlha Excel.
        pRH_df_filtered_rubrica (DataFrame): DataFrame filtrada por número do vínculo do servidor e número da rubrica. Utilizado apenas no caso da ocorrência 146, que inseri múltiplas rubricas na ocorrência.
        num_parcelas (str): Número de parcelas do pagamento a ser realizado.
        percentual (str): Percentual a ser pago.
        num_processo (str): Número do Processo Judicial.
        tipo_ordem (str): Tipo da ordem do Processo Judicial.
        cod_diploma_legal (str): Código do Diploma Legal.

    Returns:
        bool: Indica se o campo foi preenchido com sucesso.
        str: Retorna o texto do alert de inserção realizada com sucesso, ou de erro caso não encontre o alert.
    """
    try:
        selecionar_ocorrencia(driver, ocorrencia.cod)
        # Idêntico para -> 909, 1007, 1067, 1068, 1271
        # Data Término não modificável -> 613, 510, 404
        # Não modifica nenhum e adiciona Número de parcelas -> 146
        preencher_vinculo_datas(driver, servidor_ocorrencia.cpf, servidor_ocorrencia.vinculo, ocorrencia.cod, inicio_da_folha)
        # Campos indênticos para todos os códigos de ocorrências
        preencher_diploma_legal(driver, servidor_ocorrencia.num_diario_oficial, servidor_ocorrencia.dtdo)
        if ocorrencia.cod in ("510", "404", "1068"):
            preencher_informacoes(driver, numerador_fracao, denominador_fracao, percentual, ocorrencia.fracao)
        # Preenche os dados Rubrica (Valor da Parcela = 1/3 Férias Indenizadas)
        if ocorrencia.cod == "613":
            preencher_rubrica_valor_parcela(driver, ocorrencia.valor_informado)
        if ocorrencia.cod == "146":
            preencher_valores_mensais(driver, pRH_df_filtered_rubrica)
        # if ocorrencia.cod == 1007:
            # preencher_decisao_judicial(driver, num_processo, tipo_ordem)
        preencher_historico(driver, servidor_ocorrencia.obs)
    except Exception as e:
        logging.error(f"Erro na realização de inclusões de aposentadoria. Erro - {e}")
        raise
    finally:
        # Clica no botão de incluir
        # click(driver, (By.NAME, "OK"))
        if alert_is_present(driver):
            alert = driver.switch_to.alert
            texto = alert.text
            alert.accept()
        else:
            texto = "Não foi possível identificar o resultado da inclusão."
        return texto



def selecionar_ocorrencia(driver: webdriver, codigo_ocorrencia: str, raise_exception: bool = True) -> bool:
    """
    Seleciona o código da ocorrência.

    Args:
        driver (WebDriver): Instância do WebDriver.
        codigo_ocorrencia (str): Código da ocorrência.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        click(driver, (By.XPATH, "/html/body/form/center/table/tbody/tr[1]/td[2]/input[2]"))
        # Salva o contexto atual
        janela_original = driver.current_window_handle
        # Muda para outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break

        # Seleciona a ocorrência no pop-up
        click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{codigo_ocorrencia}']"))
        click(driver, (By.XPATH, "/html/body/form/center/input"))
        # Volta para o contexto original
        driver.switch_to.window(janela_original)
        switch_to_frame(driver, (By.NAME, "principal"))
        return True
    except Exception as e:
        logging.error(f"Erro na seleção do código da ocorrência. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro na seleção do código da ocorrência.")
        return False


def preencher_vinculo_datas(driver: webdriver, cpf: str, vinculo: str, codigo_ocorrencia: str, inicio_da_folha: str, termino_pagamento: str = None, numero_parcelas: str = "1", raise_exception: bool = True) -> bool:
    """
    Preenche o vínculo e as datas "Data de Início Pagamento" e "Data de Término Pagamento" na página. Preenche o "Número de Parcelas".

    Args:
        driver (WebDriver): Instância do WebDriver.
        cpf (str): Número de CPF do servidor.
        vinculo (str): Vínculo do servidor.
        codigo_ocorrencia (str): Código da ocorrência que está sendo realizada.
        inicio_da_folha (str): Data de abertura da folha de pagamento. A data deve vir formatada em YYYY-MM-DD.
        termino_pagamento (str): Data de término do pagamento, quando aplicável. A data deve vir formatada em YYYY-MM-DD.
        numero_parcelas (str): Número de parcelas do pagamento. str(1) por padrão.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        # Website auto formata. Enviar formatado duplica o formato e quebra o valor.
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

            # 909 e 1271 ficam com a "Data de Término Pagamento" em branco
            # A príncipio, sempre o último dia do mês
            if codigo_ocorrencia not in ("909", "1271"):
                send_keys(driver, (By.NAME, "diaFimPagamento"), f"{monthrange(int(inicio_da_folha[4:]), int(inicio_da_folha[2:4]))[1]}")
                send_keys(driver, (By.NAME, "mesFimPagamento"), f"{inicio_da_folha[2:4]}")
                send_keys(driver, (By.NAME, "anoFimPagamento"), f"{inicio_da_folha[4:]}")
        # else:
            # send_keys(driver, (By.NAME, "numrParcelas"), numero_parcelas)
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento da seção vinculo_data. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento dos dados do Servidor ou Pagamento.")
        return False


def preencher_diploma_legal(driver: webdriver, numero_diario_oficial: str, data_publicacao_diario: str, codigo_diploma: str = "52", raise_exception: bool = True) -> bool:
    """
    Preenche a seção "Diploma Legal" na página. Utilizado por todos os códigos. Suporta, atualmente, apenas o diploma de valor "52" — Diário Oficial.

    Args:
        driver (WebDriver): Instância do WebDriver.
        codigo_diploma (str): Código do Diploma Legal.
        numero_diario_oficial (str): Número do Diário Oficial. str(52) por padrão.
        data_publicacao_diario (str): Data de publicação do Diário Oficial. A data deve vir formatada em YYYY-MM-DD.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        click(driver, (By.XPATH, "/html/body/form/center/table[2]/tbody/tr[2]/td[2]/input[2]"))
        # Salva o contexto atual
        janela_original = driver.current_window_handle
        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break

        send_keys(driver, (By.NAME, "filtroGridRh"), codigo_diploma)
        click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='codg_{codigo_diploma}']"))
        click(driver, (By.XPATH, "//input[@class='botao' and @value='ok']"))

        # Volta para o contexto original
        driver.switch_to.window(janela_original)
        switch_to_frame(driver, (By.NAME, "principal"))

        send_keys(driver, (By.NAME, "numDiplomaLegal"), numero_diario_oficial)
        send_keys(driver, (By.NAME, "diaDL"), data_publicacao_diario[8:10])
        send_keys(driver, (By.NAME, "mesDL"), data_publicacao_diario[5:7])
        send_keys(driver, (By.NAME, "anoDL"), data_publicacao_diario[0:4])
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento da seção Informações. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento da seção Informações.")
        return False


def preencher_informacoes(driver: webdriver, numerador_fracao: str = None, denominador_fracao: str = None, percentual: str = None, multiplicador: str = None, raise_exception: bool = True) -> bool:
    """
    Preenche a seção "Informações" na página.

    Args:
        driver (WebDriver): Instância do WebDriver.
        numerador_fracao (str): Numerador Fração. Tenta preencher apenas se um valor for passado.
        denominador_fracao (str): Denominador Fração. Tenta preencher apenas se um valor for passado.
        percentual (str): Percentual. Tenta preencher apenas se um valor for passado.
        multiplicador (str): Multiplicador. Tenta preencher apenas se um valor for passado.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        if numerador_fracao is not None: send_keys(driver, (By.NAME, "txtNumeradorFracao"), numerador_fracao)
        if denominador_fracao is not None: send_keys(driver, (By.NAME, "txtDenominadorFracao"), denominador_fracao)
        if percentual is not None: send_keys(driver, (By.NAME, "txtPercentual"), percentual)
        # Converte para float para realizar a formatação correta. 4 digitos após a vírgula.
        multiplicador = f"{float(multiplicador):.4f}".replace(".", ",")
        if multiplicador is not None: send_keys(driver, (By.NAME, "txtMultiplicador"), multiplicador)
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento da seção Informações. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento da seção Informações.")
        return False


def preencher_rubrica_valor_parcela(driver: webdriver, valor_parcela: str, raise_exception: bool = True) -> bool:
    """
    Preenche a seção "Rubrica" na página e Valor da Parcela.

    Args:
        driver (WebDriver): Instância do WebDriver.
        valor_parcela (str): Valor da Parcela.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        # O campo é formatado automaticamente pela página, e re-inseri os valores caso limpe o campo.
        # Formata o valor para o necessário. 1400.08 -> 1.400,08 OU 400.08 -> 400,08
        valor_parcela = valor_parcela[:-6]+(valor_parcela.replace(".", ","))[-6:] if len(valor_parcela) >= 7 else valor_parcela.replace(".", ",")
        send_keys(driver, (By.NAME, "txtValorInformadoRubrica"), valor_parcela, clear_field=False)
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento da seção Rubrica. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento da seção Rubrica.")
        return False


def preencher_decisao_judicial(driver: webdriver, numero_processo: str, tipo_ordem: str, raise_exception: bool = True) -> bool:
    """
    Preenche os campos da seção de Decisão Judicial.

    Args:
        driver (WebDriver): Instância do WebDriver.
        numero_processo (str): Número do processo a ser selecionado.
        tipo_ordem (str): Tipo de ordem judicial a ser selecionado; "Provisória" ou "Definitiva".
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        send_keys(driver, (By.NAME, "numProcesso"), numero_processo)
        if (tipo_ordem == "Definitiva"):
            select_option(driver, (By.NAME, "tpOrdemJudicial"), option_value="D")
        if (tipo_ordem == "Provisória"):
            select_option(driver, (By.NAME, "tpOrdemJudicial"), option_value="P")
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento dos dados da Decisão Judicial. Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento dos dados da Decisão Judicial.")
        return False


def preencher_valores_mensais(driver: webdriver, pRH_df_filtered_rubrica: pd.DataFrame, raise_exception: bool = True) -> bool:
    """
    Adiciona os valores de todos os pagamentos mensais inseridos na planilha passada, depois, preenche o valor total. A planilha passada já deve estar filtrada por código da ocorrência e número da rúbrica.

    Args:
        driver (WebDriver): Instância do WebDriver.
        pRH_df_filtered_rubrica (DataFrame): DataFrame contendo os dados de cada pagamento mental. Lê os seguintes campos na DataFrame: chave, vinculo, cpf, cod, rubrica, ano, mes, fracao, valor_informado, status. A DataFrame já deve estar filtrada por código da ocorrência e número da rúbrica.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        rubrica_index = 0
        qt_rubricas = len(pRH_df_filtered_rubrica.index)
        cod_rubrica = pRH_df_filtered_rubrica.iloc[0, 4]
        if cod_rubrica == "1101041":
            print()

        # Trigger na janela de seleção de rubricas. O click não funciona.
        # driver.execute_script("""
        # document.Navegacao.proximoFoco.value='txtValorInformadoRubrica';
        # chamaRubrica();
        # """)
        click(driver, (By.XPATH, "/html/body/form/center/table[3]/tbody/tr[2]/td[2]/input[2]"))
        # Salva o contexto atual.
        janela_original = driver.current_window_handle
        # Muda para o outro contexto (janela de seleção de rubricas).
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        send_keys(driver, (By.NAME, "filtroGridRh"), cod_rubrica)
        click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{cod_rubrica}']"))
        click(driver, (By.XPATH, "/html/body/form/center[2]/input[1]"))
        driver.switch_to.window(janela_original)
        # Volta para o contexto original.
        switch_to_frame(driver, (By.NAME, "principal"))

        # valor_total = 0.00
        # Loopa em cada linha do DataFram informado inserindo os dados daquela linha nos campos apropriados.
        while rubrica_index < qt_rubricas:
            ln_ocorrencia = pRH_df_filtered_rubrica.iloc[rubrica_index].to_dict()
            ocorrencia = Ocorrencia(
                chave = ln_ocorrencia.get("chave"),
                vinculo = ln_ocorrencia.get("vinculo"), #
                cpf = ln_ocorrencia.get("cpf"),
                cod = ln_ocorrencia.get("cod"),
                rubrica = ln_ocorrencia.get("rubrica"),
                ano = ln_ocorrencia.get("ano"),
                mes = ln_ocorrencia.get("mes"),
                fracao = ln_ocorrencia.get("fracao"),
                valor_informado = ln_ocorrencia.get("valor_informado"),
                status = ln_ocorrencia.get("status")
            )

            click(driver, (By.NAME, "txtMesCompetencia"))
            send_keys(driver, (By.NAME, "txtMesCompetencia"), ocorrencia.mes)
            click(driver, (By.NAME, "txtAnoCompetencia"))
            send_keys(driver, (By.NAME, "txtAnoCompetencia"), ocorrencia.ano)
            click(driver, (By.NAME, "txtValorCompetencia"))
            send_keys(driver, (By.NAME, "txtValorCompetencia"), ocorrencia.valor_informado.replace(".", ","))
            time.sleep(1)
            click(driver, (By.XPATH, "/html/body/form/center/table[4]/tbody/tr[2]/td/table/tbody/tr[4]/td/center/input[1]"))
            # valor_total = valor_total + float(ocorrencia.valor_informado.replace(",", "."))

            rubrica_index = rubrica_index + 1

        # Formata o valor total antes de enviar para o campo adequado.
        # valor_total = str(valor_total)[:-3]+","+str(valor_total)[-2:]
        # # Precisa enviar duas vezes e com o click, ou retorna StaleElementReference.
        # valor_total_input = driver.find_element(By.NAME, "txtValorInformadoRubrica")
        # valor_total_input.click()
        # send_keys(driver, (By.NAME, "txtValorInformadoRubrica"), valor_total, clear_field=False)
        return True
    except Exception as e:
        logging.error(f"Erro na inserção de valores mensais. Erro - {e}", "error")
        if raise_exception:
            raise Exception(f"Erro no preenchimento de valores de cada mês da rubrica - {cod_rubrica}")
        return False


def preencher_historico(driver: webdriver, historico_obs: str, raise_exception: bool = True) -> bool:
    """
    Preenche o campo "Histórico" na página de pagamentos especiais. Utilizado por todos os códigos de ocorrências.

    Args:
        driver (WebDriver): Instância do WebDriver.
        historico_obs (str): Descrição do Histórico a ser adicionado.
        raise_exception (bool): Se o método deve retornar uma exception ou um boolean em caso de erros. Retorna uma exception por padrão.

    Returns:
        bool: Indica se o texto foi inserido com sucesso. Ou joga uma Exception caso não tenha sido inserido com sucesso, se raise_exception estiver ativa.
    """
    try:
        # Alguns códigos de ocorrências dão reload na página na primeira interação, resultando em StaleElementReferenceException
        # O click consome o reload para evitar o erro de ser gerado no send_keys
        send_keys(driver, (By.NAME, "historico"), "")
        send_keys(driver, (By.NAME, "historico"), historico_obs)
        return True
    except Exception as e:
        logging.error(f"Erro no preenchimento do campo \"Histórico\". Erro - {e}", "error")
        if raise_exception:
            raise Exception("Erro no preenchimento do campo \"Histórico\".")
        return False