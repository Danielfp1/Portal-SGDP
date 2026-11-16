import calendar
import logging
import re
import time
import os

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException, NoAlertPresentException
from app.utils.selenium_utils import iniciar_chrome, click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input, clear
from selenium.webdriver.common.alert import Alert

from selenium import webdriver
from app.config.socketio import socketio


def _ultimo_dia_mes(mes, ano, referencia=None):
    """Retorna (dia, mes, ano) do último dia do mês de referência."""
    mes_int = None
    ano_int = None
    if referencia:
        m = re.search(r"(\d{1,2})\s*/\s*(\d{4})", str(referencia))
        if m:
            mes_int = int(m.group(1))
            ano_int = int(m.group(2))
    if not mes_int and mes:
        try:
            mes_int = int(mes)
        except (ValueError, TypeError):
            mes_int = None
    if not ano_int and ano:
        try:
            ano_int = int(ano)
        except (ValueError, TypeError):
            ano_int = None

    if not mes_int or not (1 <= mes_int <= 12):
        mes_int = time.localtime().tm_mon
    if not ano_int:
        ano_int = time.localtime().tm_year

    ultimo_dia = calendar.monthrange(ano_int, mes_int)[1]
    return str(ultimo_dia).zfill(2), str(mes_int).zfill(2), str(ano_int)

def realizar_login_rhn(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Espera a página carregar: ou já está logado, ou aparece o campo de usuário
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.ID, "usernameUserInput"))))

    # Verifica se já estava logado
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    usuario = os.getenv("usuario_Expresso")
    senha = os.getenv("senha_Expresso")

    # Envia o usuário
    clear(driver, (By.ID, "usernameUserInput"))
    send_keys(driver, (By.ID, "usernameUserInput"), usuario)

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), senha)

    # Clica no botão de login
    # click(driver, (By.XPATH, '//*[text()="Entrar"]'))
    click(driver, (By.ID, "sign-in-button"))

    WebDriverWait(driver, 30).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))))

    if len(driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')) > 0:
        # Encontra o container de texto rolável e rola até o final (scrollTop = scrollHeight)
        try:
            driver.execute_script("""
                const scrollableDiv = document.querySelector('.texto-termos');
                if (scrollableDiv) {
                    scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                }
            """)
            time.sleep(1) # Pequena pausa para garantir que o evento de scroll seja processado
        except Exception as e:
            print(f"Erro ao rolar os termos de uso: {e}")

        # Clica no botão de acordo
        click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

    # Espera o "Sistema de Frequência" aparecer após o login (ou a mensagem de falha)
    WebDriverWait(driver, 30).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e a senha e tente novamente."]'))))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def bot_lancar_acerto_rhnet(
    processo,
    cpf,
    vinculo,
    tipo_aposentadoria,
    portaria,
    data_publicacao,
    mes,
    ano,
    acertos=None,
    driver=None,
):
    driver_proprio = False
    try:
        if driver is None:
            driver = iniciar_chrome()
            driver_proprio = True

            if not realizar_login_rhn(driver):
                logging.error("Login to RHnet failed.")
                return {"success": False, "message": "Falha no login do RHNet (Expresso)."}

            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))
            )
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            time.sleep(1)

        if isinstance(acertos, list) and acertos:
            lista_acertos = [
                oc for oc in acertos
                if isinstance(oc, dict)
                and str((oc.get("detalhes") or {}).get("status") or oc.get("status") or "cadastrado").strip().lower()
                not in ("lançado_rhnet", "lancado_rhnet")
            ]
            if not lista_acertos:
                return {
                    "success": False,
                    "message": "Todas as ocorrências informadas já possuem status 'lançado_rhnet'.",
                }
        else:
            lista_acertos = [{}]
        mensagens = []

        for ocorrencia in lista_acertos:
            driver.switch_to.default_content()
            if not navigate_to_ocorrencias_servidor(driver):
                logging.error("Navigation to 'Pagamento Especial' failed.")
                return {"success": False, "message": "Falha na navegação RHNet (Pagamento Especial)."}

            success, message = fill_form_and_select_option(
                driver,
                cpf,
                processo,
                vinculo,
                tipo_aposentadoria,
                portaria,
                data_publicacao,
                mes,
                ano,
                ocorrencia=ocorrencia,
            )
            mensagens.append(message)
            if not success:
                return {"success": False, "message": message}

        return {
            "success": True,
            "message": f"{len(lista_acertos)} ocorrência(s) lançada(s) no RHNet com sucesso.",
            "data": {"mensagens": mensagens},
        }

    except Exception as e:
        logging.error(f"Erro no lançamento de acerto do processo {processo}: {str(e)}")
        return {"success": False, "message": str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()


def bot_lancar_acerto_rhnet_lote(processos, mes, ano):
    """Executa o lançamento de acertos no RHNet para cada processo usando um único navegador."""
    resultados = []
    driver = None

    try:
        driver = iniciar_chrome()

        if not realizar_login_rhn(driver):
            logging.error("Login to RHnet failed.")
            return {"success": False, "message": "Falha no login do RHNet (Expresso)."}

        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))
        )
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        time.sleep(1)

        for proc in processos:
            processo_id = proc.get("processo")
            try:
                resultado = bot_lancar_acerto_rhnet(
                    processo=processo_id,
                    cpf=proc.get("cpf"),
                    vinculo=proc.get("vinculo"),
                    tipo_aposentadoria=proc.get("tipo_aposentadoria"),
                    portaria=proc.get("portaria"),
                    data_publicacao=proc.get("data_publicacao"),
                    mes=mes,
                    ano=ano,
                    acertos=proc.get("acertos", []),
                    driver=driver,
                )
            except Exception as exc:
                logging.exception("Erro no processo %s durante lote de lançamento RHNet", processo_id)
                resultado = {"success": False, "message": str(exc)}

            resultados.append({
                "processo": processo_id,
                "superintendente_id": proc.get("superintendente_id"),
                "success": resultado.get("success", False),
                "message": resultado.get("message", ""),
                "data": resultado.get("data", {}),
            })

        return resultados

    except Exception as e:
        logging.exception("Erro crítico na execução do lote de lançamento RHNet")
        if not resultados:
            return {"success": False, "message": str(e)}
        return resultados
    finally:
        if driver:
            driver.quit()


def automate_RHnet(processo, cpf_number, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=None, ocorrencia=None):
    """Automates RHnet Pagamento Especial for a single occurrence."""
    return bot_lancar_acerto_rhnet(
        processo=processo,
        cpf=cpf_number,
        vinculo=vinculo,
        tipo_aposentadoria=tipo_aposentadoria,
        portaria=portaria,
        data_publicacao=data_publicacao,
        mes=mes,
        ano=ano,
        acertos=[ocorrencia] if ocorrencia else None,
        driver=driver,
    )


def navigate_to_ocorrencias_servidor(driver):
    """Navigate to the 'Pagamento Especial' page"""
    try:
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Pagamento Especial"]'))

    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True


def fill_form_and_select_option(
    driver,
    cpf_number,
    processo,
    vinculo,
    tipo_aposentadoria,
    portaria,
    data_publicacao,
    mes,
    ano,
    option_index=1,
    ocorrencia=None,
):
    """Fill the Pagamento Especial form according to codigo_de_ocorrencia (510, 587, 404, 613, 146, 1656)."""
    try:
        ocorrencia = ocorrencia or {}
        detalhes = ocorrencia.get("detalhes") if isinstance(ocorrencia.get("detalhes"), dict) else {}
        codigo_ocorrencia = str(
            ocorrencia.get("codigo_de_ocorrencia")
            or ocorrencia.get("codigo_ocorrencia")
            or detalhes.get("codigo_de_ocorrencia")
            or ""
        ).strip()

        if not codigo_ocorrencia:
            return False, "Código de ocorrência não informado."

        tipo_ocorr = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, 'browser1'))
        )
        tipo_ocorr.click()

        janela_original = driver.current_window_handle

        # Muda para a janela popup de seleção do código de ocorrência
        WebDriverWait(driver, 15).until(lambda d: len(d.window_handles) > 1)
        for handle in driver.window_handles:
            if handle != janela_original:
                driver.switch_to.window(handle)
                break
        driver.switch_to.default_content()

        buscar_registro = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "filtroGridRh"))
        )
        buscar_registro.clear()
        buscar_registro.send_keys(codigo_ocorrencia)

        xpath_botao = (
            f"//table//td[1]//input[(contains(@onclick, 'setarDescricao') and contains(@onclick, '{codigo_ocorrencia}')) "
            f"or (@name='selRegistro' and @value='{codigo_ocorrencia}')] "
            f"| //input[@name='selRegistro' and @value='{codigo_ocorrencia}']"
        )

        botao = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, xpath_botao))
        )

        try:
            botao.click()
            print(f"Código {codigo_ocorrencia} selecionado com sucesso.")
        except Exception as e:
            print(f"Clique normal falhou, tentando via JS: {e}")
            driver.execute_script("arguments[0].click();", botao)

        xpath_botao_ok = '//*[@id="buttonSim"] | //input[@value="OK"]'
        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, xpath_botao_ok))
        )
        botao_ok.click()

        # Retorna para a página principal
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        cpf = re.sub(r"\D", "", str(cpf_number or "")) or str(cpf_number or "")

        preencher_cpf = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "CPF"))
        )
        preencher_cpf.clear()
        preencher_cpf.send_keys(cpf)

        botao_incluir = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "Consultar"))
        )
        botao_incluir.click()

        # Clica em aceitar o alerta que aparecer
        try:
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            elif "CPF inexistente ou Usuário não pode acessar dados desse CPF" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
            elif "O CPF digitado não está associado a nenhum servidor" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
            else:
                alert.accept()
                print("Alerta genérico aceito.")

        except (NoAlertPresentException, TimeoutException):
            pass

        # Seleciona o vínculo no dropdown
        # try:
        #     dropdown_menu = WebDriverWait(driver, 30).until(
        #         EC.presence_of_element_located((By.XPATH, "//select[@name='codVinculo'] | /html/body/form/center/table[1]/tbody/tr[4]/td[2]/select"))
        #     )
        #     select = Select(dropdown_menu)
        #     alvo = str(vinculo).strip()
        #     encontrado = False

        #     for option in select.options:
        #         if alvo in option.text or option.get_attribute("value") == alvo:
        #             select.select_by_visible_text(option.text)
        #             print(f"Vínculo {alvo} selecionado com sucesso.")

        #             try:
        #                 WebDriverWait(driver, 3).until(EC.alert_is_present())
        #                 alert = driver.switch_to.alert
        #                 texto_alerta = alert.text
        #                 if "Folha processada bloqueada" in texto_alerta:
        #                     alert.accept()
        #                     return False, "Folha bloqueada"
        #                 alert.accept()
        #             except (NoAlertPresentException, TimeoutException):
        #                 pass

        #             encontrado = True
        #             break

        #     if not encontrado:
        #         try:
        #             botao_cancelar = WebDriverWait(driver, 10).until(
        #                 EC.presence_of_element_located((By.NAME, "Cancelar"))
        #             )
        #             botao_cancelar.click()
        #         except Exception:
        #             pass
        #         print(f"Vínculo {alvo} não encontrado no dropdown.")
        #         return False, "Vínculo não encontrado"

        # except Exception as e:
        #     logging.error(f"Erro ao selecionar o vínculo no dropdown: {e}")
        #     return False, "Erro no dropdown"

        # while option_index is not None: # /html/body/form/center/table[1]/tbody/tr[4]/td[2]/select
        try:
            dropdown_menu = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.NAME, "codVinculo"))
            )
            select = Select(dropdown_menu)
            
            # Converte o vínculo para string e limpa espaços
            alvo = str(vinculo).strip()
            encontrado = False

            for option in select.options:
                # Verifica se o ID do vínculo está no texto da opção ou no value
                if alvo in option.text or option.get_attribute("value") == alvo:
                    select.select_by_visible_text(option.text)
                    print(f"Vínculo {alvo} selecionado com sucesso.")

                    # Clica em aceitar o alerta que aparecer
                    try:
                        WebDriverWait(driver, 3).until(EC.alert_is_present())
                        alert = driver.switch_to.alert
                        texto_alerta = alert.text
                        print(f"Alerta detectado: {texto_alerta}")

                        if "Folha processada bloqueada" in texto_alerta:
                            alert.accept()
                            return False, "Folha bloqueada"
                        
                        alert.accept()
                        print("Alerta aceito.")

                    except (NoAlertPresentException, TimeoutException):
                        print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
                        pass

                    encontrado = True
                    break
            
            if not encontrado:
                try:
                    botao_cancelar = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.NAME, "Cancelar"))
                    )
                    botao_cancelar.click()
                except Exception:
                    pass
                print(f"Vínculo {alvo} não encontrado no dropdown.")
                return False, "Vínculo não encontrado"

        except Exception as e:
            logging.error(f"Erro ao selecionar o vínculo no dropdown: {e}")
            return False, "Erro no dropdown"

        # Campos comuns: Diploma Legal, Número e Data (campoDiplomaLegal, campoNumero, campoData)
        valor_diploma = str(detalhes.get("diploma_legal") or "8")
        valor_numero = str(detalhes.get("numero") or portaria or "")
        valor_data = str(detalhes.get("data") or data_publicacao or "")

        diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codigoDiplomaLegal"))
        )
        diploma_legal.clear()
        diploma_legal.send_keys(valor_diploma)

        num_diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "numDiplomaLegal"))
        )
        num_diploma_legal.clear()
        num_diploma_legal.send_keys(valor_numero)

        portaria_dia_value = ""
        portaria_mes_value = ""
        portaria_ano_value = ""

        if valor_data and "/" in valor_data:
            parts = valor_data.split("/")
            if len(parts) == 3:
                portaria_dia_value = parts[0]
                portaria_mes_value = parts[1]
                portaria_ano_value = parts[2]

        data_portaria_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "diaDL"))
        )
        data_portaria_dia.clear()
        data_portaria_dia.send_keys(portaria_dia_value)

        data_portaria_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "mesDL"))
        )
        data_portaria_mes.clear()
        data_portaria_mes.send_keys(portaria_mes_value)

        data_portaria_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "anoDL"))
        )
        data_portaria_ano.clear()
        data_portaria_ano.send_keys(portaria_ano_value)

        # Campos específicos por código de ocorrência
        if codigo_ocorrencia in ("510", "404"):
            valor_mult = str(detalhes.get("multiplicador") or "12")
            
            # Formata para garantir as casas decimais esperadas (ex: 12 vira 12,0000 ou 12,00)
            # Se o sistema aceitar ponto ou vírgula, ajuste conforme necessário:
            if "." in valor_mult:
                partes = valor_mult.split(".")
                valor_formatado = f"{partes[0]},{partes[1].ljust(4, '0')}"
            else:
                valor_formatado = f"{valor_mult},0000"

            campo_mult = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.NAME, "txtMultiplicador"))
            )
            
            # Limpa o campo usando JavaScript para evitar resíduos de máscara anterior
            driver.execute_script("arguments[0].value = '';", campo_mult)
            campo_mult.click()
            
            # Envia o valor formatado
            campo_mult.send_keys(valor_formatado)

        elif codigo_ocorrencia in ("587", "613", "1656"):
            # dia_fim, mes_fim, ano_fim = _ultimo_dia_mes(mes, ano, ocorrencia.get("referencia"))

            # el_dia_fim = WebDriverWait(driver, 30).until(
            #     EC.presence_of_element_located((By.NAME, "diaFimPagamento"))
            # )
            # el_dia_fim.clear()
            # el_dia_fim.send_keys(dia_fim)

            # el_mes_fim = WebDriverWait(driver, 30).until(
            #     EC.presence_of_element_located((By.NAME, "mesFimPagamento"))
            # )
            # el_mes_fim.clear()
            # el_mes_fim.send_keys(mes_fim)

            # el_ano_fim = WebDriverWait(driver, 30).until(
            #     EC.presence_of_element_located((By.NAME, "anoFimPagamento"))
            # )
            # el_ano_fim.clear()
            # el_ano_fim.send_keys(ano_fim)

            valor_parcela = str(detalhes.get("valor_parcela") or "")
            el_valor = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.NAME, "txtValorInformadoRubrica"))
            )
            el_valor.send_keys(valor_parcela)

        elif codigo_ocorrencia == "146":
            rubrica_val = str(detalhes.get("rubrica") or detalhes.get("rubrica_id") or "").strip()

            # Clica no botão browser1 da Rubrica
            xpath_btn_rubrica = (
                "//tr[descendant::td[contains(normalize-space(), 'Rubrica')]]//input[@name='browser1'] "
                "| (//input[@name='browser1'])[last()]"
            )
            btn_rubrica = WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.XPATH, xpath_btn_rubrica))
            )
            try:
                btn_rubrica.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn_rubrica)

            # Muda para a próxima janela (tabela gridRhAlign)
            WebDriverWait(driver, 15).until(lambda d: len(d.window_handles) > 1)
            for handle in driver.window_handles:
                if handle != janela_original:
                    driver.switch_to.window(handle)
                    break
            driver.switch_to.default_content()

            # Busca na coluna Código o valor da rubrica e seleciona o radio button (By.NAME("selRegistro")) na respectiva linha
            xpath_sel_rubrica = (
                f"//table[contains(@class, 'gridRhAlign') or @id='gridRhAlign' or true()]"
                f"//tr[td[normalize-space()='{rubrica_val}']]//input[@name='selRegistro'] "
                f"| //input[@name='selRegistro' and (@value='{rubrica_val}' or contains(@onclick, '{rubrica_val}'))]"
            )
            el_sel_rubrica = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, xpath_sel_rubrica))
            )
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_sel_rubrica)
                el_sel_rubrica.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el_sel_rubrica)

            # Clica no botão value="OK"
            btn_ok_rubrica = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '//input[@value="OK"] | //*[@id="buttonSim"]'))
            )
            try:
                btn_ok_rubrica.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn_ok_rubrica)

            # Retorna para a janela anterior
            driver.switch_to.window(janela_original)
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "principal"))

            # Preenche valor_parcela (txtValorInformadoRubrica)
            valor_parcela = str(detalhes.get("valor_parcela") or "")
            el_valor = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.NAME, "txtValorInformadoRubrica"))
            )
            el_valor.send_keys(valor_parcela)

            # Preenche cada linha de competência (txtMesCompetencia, txtAnoCompetencia, txtValorCompetencia) e clica em Incluir
            competencias = detalhes.get("competencias") or []
            for comp in competencias:
                if not isinstance(comp, dict):
                    continue
                comp_str = str(comp.get("competencia") or "").strip()
                comp_valor = str(comp.get("valor") or "").strip()
                comp_mes = ""
                comp_ano = ""
                if "/" in comp_str:
                    partes_comp = comp_str.split("/")
                    if len(partes_comp) == 2:
                        comp_mes = partes_comp[0].strip().zfill(2)
                        comp_ano = partes_comp[1].strip()

                el_mes_comp = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "txtMesCompetencia"))
                )
                el_mes_comp.clear()
                el_mes_comp.send_keys(comp_mes)

                el_ano_comp = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "txtAnoCompetencia"))
                )
                el_ano_comp.clear()
                el_ano_comp.send_keys(comp_ano)

                el_val_comp = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "txtValorCompetencia"))
                )
                el_val_comp.clear()
                el_val_comp.send_keys(comp_valor)

                btn_incluir_comp = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.XPATH, '//input[@value="Incluir"]'))
                )
                try:
                    btn_incluir_comp.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", btn_incluir_comp)

                time.sleep(0.5)
                try:
                    WebDriverWait(driver, 2).until(EC.alert_is_present())
                    driver.switch_to.alert.accept()
                except (NoAlertPresentException, TimeoutException):
                    pass

        # Histórico
        txt_historico = str(detalhes.get("historico") or "").strip()
        if not txt_historico:
            txt_historico = (
                f"PORTARIA: {portaria} {data_publicacao}\n"
                f"DATA APOSENTADORIA: {data_publicacao}\n"
                f"Nº PROC: {processo}\n"
                f"TIPO DE APOSENTADORIA: {tipo_aposentadoria}"
            )

        # Tenta preencher e valida, re-buscando o elemento a cada tentativa para evitar StaleElementReferenceException
        for tentativa in range(3):
            try:
                # Re-localiza o elemento a cada tentativa para garantir que ele é fresco no DOM
                texto_historico = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "historico"))
                )
                
                texto_historico.clear()
                texto_historico.send_keys(txt_historico)
                
                # Verifica o valor atual dentro do input/textarea via JavaScript
                valor_atual = driver.execute_script("return arguments[0].value;", texto_historico)
                
                if valor_atual and len(valor_atual.strip()) > 0:
                    print("Histórico preenchido com sucesso.")
                    break
                else:
                    print(f"Tentativa {tentativa + 1}: Histórico ficou em branco ou foi limpo pelo site. Tentando novamente...")
                    time.sleep(0.5)
            except StaleElementReferenceException:
                print(f"Tentativa {tentativa + 1}: Elemento ficou estagnado (StaleElement). Re-tentando...")
                time.sleep(0.5)
        
        # Fallback de segurança definitivo via JavaScript caso o send_keys falhe nas tentativas
        try:
            texto_historico = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.NAME, "historico"))
            )
            valor_final_verificacao = driver.execute_script("return arguments[0].value;", texto_historico)
            if not valor_final_verificacao or len(valor_final_verificacao.strip()) == 0:
                driver.execute_script("""
                    arguments[0].value = arguments[1];
                    arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
                    arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                """, texto_historico, txt_historico)
                print("Histórico injetado via JavaScript por segurança.")
        except Exception as e:
            print(f"Erro ao aplicar fallback JS no histórico: {e}")

        # Botão OK (incluir ocorrência)
        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//input[@name="OK" or @value="OK"] | //*[@id="buttonSim"]'))
        )
        # try:
        #     botao_ok.click()
        # except Exception:
        #     driver.execute_script("arguments[0].click();", botao_ok)

        # Clica em aceitar os alertas que aparecerem
        for _ in range(2):
            try:
                WebDriverWait(driver, 3).until(EC.alert_is_present())
                alert = driver.switch_to.alert
                texto_alerta = alert.text
                print(f"Alerta detectado: {texto_alerta}")

                if "Folha processada bloqueada" in texto_alerta:
                    alert.accept()
                    return False, "Folha bloqueada"

                alert.accept()
                print("Alerta aceito.")
            except (NoAlertPresentException, TimeoutException):
                pass

        return True, "Sucesso"

    except Exception as e:
        logging.error(f"Erro na automação: {e}")
        return False, str(e)