# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Imports locais
from app.utils.expresso_utils import realizar_login
from app.utils.rhnet_utils import acessar_rhnet
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, select_option, send_keys, switch_to_frame, switch_to_window

# =================================================================================================================================================================
# Cadastro das ocorrências da GEFOP no RHNet
# =================================================================================================================================================================

def cadastrar_ocorrencia_lp_rhnet_service(data):
    try:
        lote = data.get("lote")

        if not lote:
            return {"status": "error", "message": "Nenhuma ocorrência selecionada."}

        # Dados do servidor, iguais para todo o lote; o CPF vai sem pontuação
        cpf = data.get("cpf").replace(".", "").replace("-", "")
        vinculo = data.get("vinculo")
        posse = data.get("posse")

        resultados = []

        with iniciar_chrome() as driver:

            # Entra no RHNet pelo Expresso
            realizar_login(driver)
            acessar_rhnet(driver)

            for item in lote:
                try:
                    if not item.get("data_inicio"):
                        resultados.append({"id": item["id"], "status": "error", "message": "Data de início ausente."})
                        continue

                    # Descobre o código do tipo no RHNet pelo nome gravado na ocorrência
                    tipo = item["tipo_de_ocorrencia"].strip()
                    if tipo == "Afastamento para Exercício de Mandato Eletivo Com Opção pela Remuneração do Cargo Efetivo":
                        codigo = "4"
                    elif tipo == "Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo":
                        codigo = "5"
                    elif tipo == "Licença para Atividade Política com Remuneração":
                        codigo = "50"
                    elif tipo == "Licença para Atividade Política sem Remuneração":
                        codigo = "51"
                    elif tipo == "Licença para Tratamento de Saúde - RGPS (INSS)":
                        codigo = "57"
                    elif tipo == "Licença por Motivo de Afastamento do Cônjuge":
                        codigo = "61"
                    elif tipo == "Licença-Prêmio":
                        codigo = "65"
                    elif tipo == "Licença para Tratamento de Saúde":
                        codigo = "284"
                    elif tipo == "Licença por Motivo de Doença em Pessoa da Família com Remuneração":
                        codigo = "285"
                    elif tipo == "Prorrogação de Licença por Motivo de Doença em Pessoa da Família sem Remuneração":
                        codigo = "286"
                    elif tipo == "Licença para Interesses Particulares - CERNE":
                        codigo = "314"
                    elif tipo in ("Licença para Tratar de Interesses Particulares - Lei 13.909", "Licença para Tratar de Interesses Particulares Lei 13.909"):
                        codigo = "349"
                    elif tipo == "Averbação de Tempo de Serviço Público para Concessão de Gratificação Adicional por Tempo de Serviço":
                        codigo = "355"
                    elif tipo == "Suspensão de Período Aquisitivo para Cálculo de Adicional por Tempo de Serviço":
                        codigo = "543"
                    elif tipo == "Licença para Aprimoramento Profissional e Participação em Curso de Pós-Graduação - Lei 13.909":
                        codigo = "865"
                    elif tipo == "Prorrogação de Licença para Tratamento de Saúde":
                        codigo = "1099"
                    elif tipo in ("Disposição de Servidor sem Ônus para Origem - Órgãos e Entidades do Poder Executivo", "Disposição de Servidor sem Ônus para Origem Órgãos e Entidades do Poder Executivo"):
                        codigo = "1114"
                    elif tipo in ("Cessão de Servidor sem Ônus para o Estado Mediante Ressarcimento pelo Cessionário - Órgão Externo"):
                        codigo = "1116"
                    elif tipo == "Licença para Tratar de Interesses Particulares":
                        codigo = "1124"
                    elif tipo == "Prorrogação de Licença por Motivo de Doença em Pessoa da Família com Remuneração":
                        codigo = "1135"
                    elif tipo == "Licença para Tratar de Interesses Particulares - Decisão Judicial":
                        codigo = "1163"
                    elif tipo in ("Licença para Tratar de Interesses Particulares - Lei 10.460", "Licença para Tratar de Interesses Particulares Lei 10.460"):
                        resultados.append({"id": item["id"], "status": "error", "message": 'O RHNet não tem o tipo "Licença para Tratar de Interesses Particulares - Lei 10.460". A ocorrência não foi lançada.'})
                        continue
                    else:
                        resultados.append({"id": item["id"], "status": "error", "message": f"Tipo de ocorrência sem código no RHNet: {tipo}."})
                        continue

                    # Fecha as janelas que sobraram do item anterior e volta para a principal
                    for janela in driver.window_handles[1:]:
                        driver.switch_to.window(janela)
                        driver.close()
                    driver.switch_to.window(driver.window_handles[0])
                    driver.switch_to.default_content()
                    switch_to_frame(driver, (By.NAME, "principal"))

                    # Averbação fica em "Cadastro Funcional"; os outros tipos ficam em "Afastamento"
                    if codigo == "355":
                        click_on_invisible_element(driver, (By.XPATH, '//div[div[text()="Afastamento"] and div[text()="Penalidade"]]/div[text()="Cadastro Funcional"]'))
                        click_on_invisible_element(driver, (By.NAME, "browser1"))
                    else:
                        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))
                        click_on_invisible_element(driver, (By.NAME, "consultarTO"))

                    # Na janela da lista de tipos, pesquisa o código e marca o tipo
                    WebDriverWait(driver, 10).until(EC.number_of_windows_to_be(2))
                    driver.switch_to.window(driver.window_handles[-1])
                    send_keys(driver, (By.NAME, "filtroGridRh"), codigo)
                    click_on_invisible_element(driver, (By.XPATH, f'//input[@name="selRegistro" and @value="{codigo}"]'))

                    # Os alertas do RHNet (folha bloqueada ou qualquer outro) param o lote no except
                    if codigo == "355":

                        # Confirma o tipo e volta para a tela principal
                        click_on_invisible_element(driver, (By.XPATH, '//*[@id="buttonSim"]'))
                        if alert_is_present(driver):
                            raise UnexpectedAlertPresentException(alert_text=driver.switch_to.alert.text)
                        driver.switch_to.window(driver.window_handles[0])
                        switch_to_frame(driver, (By.NAME, "principal"))

                        # Consulta o servidor pelo CPF e espera a tela do servidor ou um alerta
                        send_keys(driver, (By.NAME, "CPF"), cpf, check_value=False)
                        click_on_invisible_element(driver, (By.NAME, "Consultar"))
                        WebDriverWait(driver, 15).until(EC.any_of(EC.alert_is_present(), EC.presence_of_element_located((By.XPATH, "/html/body/form/center/table[1]/tbody/tr[4]/td[2]/select"))))
                        if alert_is_present(driver):
                            raise UnexpectedAlertPresentException(alert_text=driver.switch_to.alert.text)

                        # Vínculo pelo número e pela posse, porque o mesmo número pode aparecer mais de uma vez
                        select_option(driver, (By.XPATH, "/html/body/form/center/table[1]/tbody/tr[4]/td[2]/select"), option_text=f"{vinculo} - {posse}")
                        if alert_is_present(driver):
                            raise UnexpectedAlertPresentException(alert_text=driver.switch_to.alert.text)

                        # Data de início (dd/mm/aaaa)
                        dia, mes, ano = item["data_inicio"].split("/")
                        send_keys(driver, (By.NAME, "diaInicio"), dia)
                        send_keys(driver, (By.NAME, "mesInicio"), mes)
                        send_keys(driver, (By.NAME, "anoInicio"), ano)

                        # Diploma legal; registros do Access não têm
                        if item.get("diploma_legal"):
                            send_keys(driver, (By.NAME, "codigoDiplomaLegal"), item["diploma_legal"])
                            send_keys(driver, (By.NAME, "numDiplomaLegal"), item["numero_diploma"])
                            ano, mes, dia = item["data_diploma"].split("-")
                            send_keys(driver, (By.NAME, "diaDL"), dia)
                            send_keys(driver, (By.NAME, "mesDL"), mes)
                            send_keys(driver, (By.NAME, "anoDL"), ano)

                    else:

                        # Confirma o tipo e volta para a tela principal
                        click_on_invisible_element(driver, (By.XPATH, '//input[@value="OK"]'))
                        if alert_is_present(driver):
                            raise UnexpectedAlertPresentException(alert_text=driver.switch_to.alert.text)
                        driver.switch_to.window(driver.window_handles[0])
                        switch_to_frame(driver, (By.NAME, "principal"))

                        # Inclui pelo CPF e espera o formulário ou um alerta
                        send_keys(driver, (By.NAME, "CPF"), cpf, check_value=False)
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="ok" and @value="Incluir"]'))
                        WebDriverWait(driver, 15).until(EC.any_of(EC.alert_is_present(), EC.presence_of_element_located((By.NAME, "vinculo"))))
                        if alert_is_present(driver):
                            raise UnexpectedAlertPresentException(alert_text=driver.switch_to.alert.text)

                        # Vínculo pelo número e pela posse, porque o mesmo número pode aparecer mais de uma vez
                        select_option(driver, (By.NAME, "vinculo"), option_text=f"{vinculo} - {posse}")

                        # Datas de início e de término (dd/mm/aaaa); o término vem depois porque o início pode preenchê-lo sozinho
                        dia, mes, ano = item["data_inicio"].split("/")
                        send_keys(driver, (By.NAME, "dataInicioDia"), dia)
                        send_keys(driver, (By.NAME, "dataInicioMes"), mes)
                        send_keys(driver, (By.NAME, "dataInicioAno"), ano)
                        dia, mes, ano = item["data_termino"].split("/")
                        send_keys(driver, (By.NAME, "dataTerminoDia"), dia)
                        send_keys(driver, (By.NAME, "dataTerminoMes"), mes)
                        send_keys(driver, (By.NAME, "dataTerminoAno"), ano)

                        # Diploma legal; registros do Access não têm
                        if item.get("diploma_legal"):

                            # Escolhe o diploma na janela de diplomas
                            click_on_invisible_element(driver, (By.NAME, "consultarDL"))
                            switch_to_window(driver, -1)
                            click_on_invisible_element(driver, (By.XPATH, f'//input[@name="selRegistro" and @value="codg_{item["diploma_legal"]}"]'))
                            click_on_invisible_element(driver, (By.XPATH, '//input[@value="ok"]'))
                            driver.switch_to.window(driver.window_handles[0])
                            switch_to_frame(driver, (By.NAME, "principal"))

                            # Número, data (ISO) e data de publicação (ISO)
                            send_keys(driver, (By.NAME, "numDL"), item["numero_diploma"])
                            ano, mes, dia = item["data_diploma"].split("-")
                            send_keys(driver, (By.NAME, "dataDLDia"), dia)
                            send_keys(driver, (By.NAME, "dataDLMes"), mes)
                            send_keys(driver, (By.NAME, "dataDLAno"), ano)
                            ano, mes, dia = item["data_publicacao"].split("-")
                            send_keys(driver, (By.NAME, "dataPublicacaoDia"), dia)
                            send_keys(driver, (By.NAME, "dataPublicacaoMes"), mes)
                            send_keys(driver, (By.NAME, "dataPublicacaoAno"), ano)

                    resultados.append({"id": item["id"], "status": "success", "message": "Formulário preenchido no RHNet."})

                except Exception as e:
                    logging.error('Erro ao lançar a ocorrência ' + str(item.get("id")) + ' no RHNet: ' + str(e) + '\n' + traceback.format_exc())

                    # Alerta do RHNet para o lote: nada é marcado e os registros continuam pendentes
                    if isinstance(e, UnexpectedAlertPresentException):
                        if alert_is_present(driver):
                            driver.switch_to.alert.accept()
                        resultados.append({"id": item.get("id"), "status": "error", "message": e.alert_text})
                        for restante in lote[len(resultados):]:
                            resultados.append({"id": restante.get("id"), "status": "error", "message": f"Não lançada: o lote parou antes ({e.alert_text})."})
                        break

                    resultados.append({"id": item.get("id"), "status": "error", "message": "Erro ao lançar a ocorrência no RHNet."})

        falhas = [r for r in resultados if r["status"] == "error"]
        if falhas:
            return {"status": "error", "message": f"{len(falhas)} de {len(resultados)} ocorrência(s) com erro.", "resultados": resultados}

        return {"status": "success", "message": "Lote processado no RHNet.", "resultados": resultados}

    except Exception as e:
        logging.error('Erro ao cadastrar as ocorrências no RHNet: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao cadastrar as ocorrências no RHNet."}
