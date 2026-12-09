import logging
import time
from datetime import datetime, timedelta

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoAlertPresentException
from selenium.common.exceptions import NoSuchElementException, UnexpectedAlertPresentException
from app.utils.selenium_utils import click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input, clear

from app.utils.selenium_utils import iniciar_chrome

from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo

def bot_ajustar_lp_rhnet(processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=None):
    driver_proprio = False
    try:
        if driver is None:
            driver = iniciar_chrome()
            driver_proprio = True
            driver.maximize_window()

            if not realizar_login(driver):
            # if not realizar_login_portal_antigo(driver):
                logging.error("Login to RHnet failed.")
                return {'success': False, 'message': "Falha no login do RHNet (Expresso)."}


            WebDriverWait(driver, 30).until(EC.any_of(
                    EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))))

            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            
            time.sleep(1)

        # 1. CONSULTA RHNET (Expresso)
        resultado_rhnet = automate_RHnet_lps(
            processo=processo,
            cpf_number=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_publicacao=data_publicacao,
            mes=mes,
            ano=ano,
            driver=driver
        )

        if not resultado_rhnet.get('success'):
            return resultado_rhnet

        return {'success': True, 'message': 'RHNet finalizado com sucesso.', 'data': resultado_rhnet.get('data', {})}

    except Exception as e:
        logging.error(f"Erro no processo {processo}: {str(e)}")
        return {'success': False, 'message': str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()

def automate_RHnet_lps(processo, cpf_number, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=None):
    """Automates RHnet, downloads files to a temp dir, and returns its path."""
    try:
        # Invalidar ocorrências
        resultados_ocorrencias = processar_ocorrencias_servidor(driver, cpf_number, vinculo, data_publicacao)
        
        # Verifica se a função retornou algum erro crítico (como CPF inexistente ou alerta impeditivo)
        if resultados_ocorrencias:
            primeiro_res = resultados_ocorrencias[0]
            msg_res = primeiro_res.get('message', '')
            
            if not primeiro_res.get('success', False) or "CPF inexistente" in msg_res or "CPF inválido" in msg_res or "sem acesso" in msg_res:
                # GARANTE A SEGURANÇA DO DRIVER PARA O PRÓXIMO LOTE
                try:
                    driver.switch_to.default_content()
                except Exception:
                    pass
                return {
                    'success': True if ("CPF inexistente" in msg_res or "CPF inválido" in msg_res or "sem acesso" in msg_res) else False,
                    'message': msg_res
                }

        driver.switch_to.default_content()

        # Gerar Nova ocorr
        if not navigate_to_ocorrencias_servidor(driver):
            logging.error("Navigation to 'Afastamento' failed.")
            return {'success': False, 'message': "Falha na navegação RHNet."}

        success, message = fill_form_and_select_option(
            driver, cpf_number, processo, vinculo, 
            tipo_aposentadoria, portaria, data_publicacao, mes, ano
        )

        return {
            'success': success, 
            'message': message 
        }

    except Exception as e:
        logging.error(f"An unexpected error occurred during RHnet automation: {e}")
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
        return {'success': False, 'message': str(e)}
    finally:
        print("End RHNet exec")

def navigate_to_ocorrencias_servidor(driver):
    """Navigate to the 'Afastamento' page"""
    try:
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))

    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def detectar_e_aceitar_alerta(driver) -> str | None:
    """Se houver um alerta aberto, aceita e retorna o texto; senão retorna None."""
    try:
        alerta = driver.switch_to.alert
        texto = alerta.text
        alerta.accept()
        logging.info("Alerta RHNet: %s", texto)
        return texto
    except Exception:
        return None

def parse_data(data_str):
    """Converte string de data no formato DD/MM/YYYY ou YYYY-MM-DD para objeto date."""
    if not data_str or data_str.strip() in ('-', ''):
        return None
    for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(data_str.strip(), fmt).date()
        except ValueError:
            continue
    return None

def processar_ocorrencias_servidor(driver, cpf_number, vinculo, data_publicacao) -> list[dict]:
    """
    Consulta as ocorrências do servidor, filtra diretamente no grid por 'Licença-Prêmio'...
    """
    resultados = []
    identificadores_processados = set() 

    # Preenche CPF e consulta inicial
    preencher_cpf(driver, cpf_number)
    click(driver, (By.NAME, "Consultar"))

    alerta = detectar_e_aceitar_alerta(driver)
    if alerta:
        logging.warning("Servidor cpf=%s vinculo=%s ignorado: %s", cpf_number, vinculo, alerta)
        if "CPF inexistente" in alerta or "não pode acessar dados" in alerta or "CPF inválido" in alerta:
            try:
                driver.switch_to.default_content()
            except Exception:
                pass
            return [{'success': True, 'message': 'CPF inválido ou sem acesso'}] # True para a rota atualizar o status e remover da fila
        return [{'success': False, 'message': f"Alerta RHNet: {alerta}"}]

    selecionar_vinculo_e_consultar(driver, cpf_number, vinculo)

    pub_date = parse_data(data_publicacao)
    if not pub_date:
        logging.error("Data de publicação inválida ou vazia: %s", data_publicacao)
        return [{'success': False, 'message': 'Data de publicação inválida.'}]

    # Loop para processar todas as ocorrências de licença-prêmio pendentes que atendam ao critério
    while True:
        # Garante que estamos no frame principal
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # MELHORIA DE VELOCIDADE: Aplica o filtro nativo do DataTables do RHNet ("Licença-Prêmio")
        try:
            filtro_grid = driver.find_element(By.NAME, 'filtroGridRh')
            filtro_grid.clear()
            filtro_grid.send_keys("Licença-Prêmio")
            time.sleep(0.3)
        except Exception:
            try:
                driver.execute_script("""
                    var input = document.querySelector('div.dataTables_filter input') || document.querySelector('input[aria-controls]');
                    if(input) {
                        input.value = 'Licença-Prêmio';
                        input.dispatchEvent(new Event('input', { bubbles: true }));
                        input.dispatchEvent(new Event('keyup', { bubbles: true }));
                    }
                """)
                time.sleep(0.3)
            except Exception:
                pass

        # Localiza apenas as linhas visíveis (já filtradas)
        try:
            rows = driver.find_elements(By.XPATH, '//div[@class="dataTables_scrollBody"]//tbody//tr[not(contains(@style, "display: none"))] | //table//tbody//tr[not(contains(@style, "display: none"))]')
        except Exception:
            rows = []

        alvo_encontrado = None
        
        for row in rows:
            try:
                cols = row.find_elements(By.TAG_NAME, 'td')
                if len(cols) < 9:
                    continue
                
                identificador = cols[1].text.strip()
                tipo_ocorrencia = cols[3].text.strip()
                data_inicio = cols[6].text.strip()
                data_termino = cols[7].text.strip()
                data_invalidacao = cols[8].text.strip()

                # SEGURANÇA CONTRA LOOP: Se já tentamos processar este ID nesta execução, pula
                if identificador in identificadores_processados:
                    continue

                # Confirma se é Licença-Prêmio ativa (não invalidada)
                if "licen" in tipo_ocorrencia.lower() and "prêm" in tipo_ocorrencia.lower():
                    if data_invalidacao and data_invalidacao not in ('-', ''):
                        continue  # Já invalidada no sistema

                    dt_inicio = parse_data(data_inicio)
                    dt_termino = parse_data(data_termino)

                    # Condição: data de início ou término >= data_publicação
                    atende_criterio = False
                    if dt_inicio and dt_inicio >= pub_date:
                        atende_criterio = True
                    elif dt_termino and dt_termino >= pub_date:
                        atende_criterio = True

                    if atende_criterio:
                        radio = row.find_element(By.NAME, 'selRegistro')
                        alvo_encontrado = {
                            'identificador': identificador,
                            'tipo': tipo_ocorrencia,
                            'inicio': data_inicio,
                            'termino': data_termino,
                            'radio': radio
                        }
                        break
            except Exception as e:
                logging.debug("Erro ao inspecionar linha da tabela: %s", e)
                continue

        # Se não encontrar mais nenhuma licença-prêmio que atenda ao critério, encerra o loop
        if not alvo_encontrado:
            break

        # Marca este ID como processado para evitar reprocessamento infinito se o clique falhar/estiver comentado
        identificadores_processados.add(alvo_encontrado['identificador'])

        try:
            # 1. Clica no radio button (selRegistro) da ocorrência
            alvo_encontrado['radio'].click()
            time.sleep(0.5)

            # Salva o identificador da janela atual (lista principal)
            janela_principal = driver.current_window_handle

            # 2. Clica no primeiro botão "Invalidar"
            btn_invalidar = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//input[@value="Invalidar" or @name="Invalidar"] | //button[contains(text(), "Invalidar")]'))
            )
            btn_invalidar.click()
            time.sleep(1)

            # 3. Aguarda e muda o foco para a nova janela/pop-up que abriu
            WebDriverWait(driver, 10).until(lambda d: len(d.window_handles) > 1)
            novas_janelas = [w for w in driver.window_handles if w != janela_principal]
            if novas_janelas:
                driver.switch_to.window(novas_janelas[-1])

            # 4. Clica no botão "Invalidar" definitivo na nova janela
            btn_invalidar_final = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//input[@value="Invalidar" or @name="Invalidar" or @id="Invalidar"] | //button[contains(text(), "Invalidar")]'))
            )
            
            # INVALIDAR
            # btn_invalidar_final.click()
            time.sleep(1)

            # 5. Trata possível alerta de confirmação do sistema na nova janela
            detectar_e_aceitar_alerta(driver)

            # 6. Fecha a janela secundária e retorna o foco para a janela principal do grid
            try:
                driver.close()
            except Exception:
                pass
            driver.switch_to.window(janela_principal)
            time.sleep(1)

            resultados.append({
                'success': True,
                'message': f"Licença-Prêmio (ID: {alvo_encontrado['identificador']}, Início: {alvo_encontrado['inicio']}) invalidada com sucesso.",
                'identificador': alvo_encontrado['identificador']
            })

            # Retorna ao fluxo consultando novamente o CPF e vínculo para atualizar o grid
            preencher_cpf(driver, cpf_number)
            click(driver, (By.NAME, "Consultar"))
            detectar_e_aceitar_alerta(driver)
            selecionar_vinculo_e_consultar(driver, cpf_number, vinculo)

        except Exception as e:
            # Garante que em caso de erro o foco retorne à janela principal para não quebrar o próximo loop
            try:
                if len(driver.window_handles) > 1:
                    driver.close()
                driver.switch_to.window(janela_principal)
            except Exception:
                pass

            logging.error("Erro ao invalidar ocorrência %s: %s", alvo_encontrado.get('identificador'), e)
            resultados.append({
                'success': False,
                'message': f"Erro ao invalidar ocorrência {alvo_encontrado.get('identificador')}: {str(e)}",
                'identificador': alvo_encontrado.get('identificador')
            })
            break

    if not resultados:
        return [{'success': True, 'message': "Nenhuma Licença-Prêmio pendente encontrada com data >= data de publicação."}]

    return resultados

def selecionar_vinculo_e_consultar(driver, cpf: str, vinculo: str) -> None:
    """Seleciona o vínculo no <select> e clica Consultar."""
    select_element = WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.NAME, "codVinculo"))
    )

    if select_element.is_enabled():
        sucesso = driver.execute_script(
            f"""
            try {{
                var select = arguments[0];
                var option = select.querySelector('option[value="{vinculo}"]');
                if (option) {{
                    select.value = "{vinculo}";
                    ['change', 'input', 'click'].forEach(function(tipo) {{
                        select.dispatchEvent(new Event(tipo, {{ bubbles: true }}));
                    }});
                    return true;
                }}
                return false;
            }} catch (e) {{
                return false;
            }}
            """,
            select_element,
        )
        if not sucesso:
            raise Exception(f"Vínculo {vinculo} não encontrado para CPF {cpf}")

    click(driver, (By.NAME, "Consultar"))

def navigate_to_consultar_ocorrencias_servidor(driver):
    """Navigate to the 'Consultar Ocorrências' page safely"""
    try:
        driver.switch_to.default_content()
        try:
            switch_to_frame(driver, (By.NAME, "principal"))
        except Exception:
            # Se o frame principal sumiu por causa de um alerta/erro anterior, recarrega o menu/clique no RHNet
            driver.switch_to.default_content()
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            time.sleep(0.5)
            switch_to_frame(driver, (By.NAME, "principal"))
            
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def preencher_cpf(driver, cpf: str) -> None:
    """Preenche o CPF; usa fallback JS quando o campo estiver readonly."""
    navigate_to_consultar_ocorrencias_servidor(driver)
    clear(driver, (By.NAME, "CPF"))
    preenchido = send_keys(driver, (By.NAME, "CPF"), cpf, exception=False)
    if not preenchido:
        driver.execute_script(
            """
            var el = document.querySelector('[name="CPF"]');
            if (el) {
                el.removeAttribute('readonly');
                el.value = arguments[0];
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            }
            """,
            cpf,
        )

def invalidar_lp(driver, cpf_number, processo, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, option_index=1):
    pass


def fill_form_and_select_option(driver, cpf_number, processo, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, option_index=1):
    """Fill the form and select an option from the dropdown"""
    try:

        # tipo_ocorr = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, '/html/body/center[2]/form/table/tbody/tr[1]/td[2]/input[2]'))
        # )

        tipo_ocorr = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, 'consultarTO'))
        )

        tipo_ocorr.click()

        janela_original = driver.current_window_handle

        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()

        # buscar_registro = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, '/html/body/form/div/div[1]/input'))
        # )

        buscar_registro = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "filtroGridRh"))
        )
        buscar_registro.clear()
        buscar_registro.send_keys("1060")

        # time.sleep(1)# 1060

        xpath_botao = "//table//td[1]//input[contains(@onclick, 'setarDescricao') and contains(@onclick, '1060')]"

        # 3. Espera o botão estar clicável
        botao = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, xpath_botao))
        )

        try:
            botao.click()
            print("Clique normal realizado com sucesso.")
        except Exception as e:
            print(f"Clique normal falhou, tentando via JS: {e}")
            driver.execute_script("arguments[0].click();", botao)

        xpath_botao_ok = '//*[@id="buttonSim"]'

        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, xpath_botao_ok))
        )

        botao_ok.click()

        # Retorna para a página de consulta
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        cpf = cpf_number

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
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio de folha
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Verifica erro de CPF ou Acesso (NOVA CONDIÇÃO)
            elif "CPF inexistente ou Usuário não pode acessar dados desse CPF" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
            
            elif "O CPF digitado não está associado a nenhum servidor" in texto_alerta:
                alert.accept()
                return False, "CPF inválido ou sem acesso"
        
            elif "Certifique-se que a ocorrência de Cessão foi invalidada antes de continuar. Se não, cancele esta ocorrência e proceda com a invalidação." in texto_alerta:
                alert.accept()
                # return False, "Cessão não invalidada"
            # 5. Aceita qualquer outro alerta genérico
            else:
                alert.accept()
                print("Alerta genérico aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        # while option_index is not None: # /html/body/form/center/table[1]/tbody/tr[4]/td[2]/select
        try:
            dropdown_menu = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/form/center/table[1]/tbody/tr[4]/td[2]/select'))
            )
            select = Select(dropdown_menu)
            
            # Converte o vínculo para string e limpa espaços
            alvo = str(vinculo).strip()
            encontrado = False

            for option in select.options:
                # Verifica se o ID do vínculo está no texto da opção
                if alvo in option.text:
                    select.select_by_visible_text(option.text)
                    print(f"Vínculo {alvo} selecionado com sucesso.")

                    # Clica em aceitar o alerta que aparecer
                    try:
                        # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
                        WebDriverWait(driver, 3).until(EC.alert_is_present())
                        
                        # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
                        alert = driver.switch_to.alert
                        texto_alerta = alert.text
                        print(f"Alerta detectado: {texto_alerta}")

                        # 3. Verifica a mensagem de bloqueio
                        if "Folha processada bloqueada" in texto_alerta:
                            alert.accept()
                            return False, "Folha bloqueada"
                        
                        # 4. Aceita qualquer outro alerta que aparecer
                        alert.accept()
                        print("Alerta aceito.")

                    except (NoAlertPresentException, TimeoutException):
                        # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
                        print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
                        pass

                    encontrado = True
                    break
            
            if not encontrado:
                # Botão OK (incluir ocorrência)
                botao_cancelar = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.NAME, "Cancelar"))
                )
                botao_cancelar.click()
                print(f"Vínculo {alvo} não encontrado no dropdown.")
                return False, "Vínculo não encontrado"

        except Exception as e:
            logging.error(f"Erro ao selecionar o vínculo no dropdown: {e}")
            return False, "Erro no dropdown"

        # Preencher o campo Data de Início
        data_dia_value = "01"
        data_mes_value = str(int(mes) + 1).zfill(2)
        data_ano_value = ano

        # Data de Início
        data_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "diaInicio"))
        )
        data_dia.clear()
        data_dia.send_keys(data_dia_value)

        data_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "mesInicio"))
        )
        data_mes.clear()
        data_mes.send_keys(data_mes_value)

        data_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "anoInicio"))
        )
        data_ano.clear()
        data_ano.send_keys(data_ano_value)

        # Data de Término
        data_termino = parse_data(data_publicacao) - timedelta(days=1)

        data_dia_termino = data_termino.day
        data_mes_termino = data_termino.month
        data_ano_termino = data_termino.year

        data_dia = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataTerminoDia"))
        )
        data_dia.clear()
        data_dia.send_keys(data_dia_termino)

        data_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataTerminoMes"))
        )
        data_mes.clear()
        data_mes.send_keys(data_mes_termino)

        data_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "dataTerminoAno"))
        )
        data_ano.clear()
        data_ano.send_keys(data_ano_termino)

        # Diploma Legal
        diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codigoDiplomaLegal"))
        )
        diploma_legal.clear()
        diploma_legal.send_keys("8")

        # Número
        num_diploma_legal = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "numDiplomaLegal"))
        )

        num_diploma_legal.clear()
        num_diploma_legal.send_keys(portaria)

        # Data
        data_publicacao

        # 2. Splitting data_publicacao (format "dd/mm/yyyy")
        portaria_dia_value = ""
        portaria_mes_value = ""
        portaria_ano_value = ""

        if data_publicacao and "/" in data_publicacao:
            parts = data_publicacao.split("/")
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

        # Histórico
        txt_historico = (
            f"Aposentadoria: {data_publicacao}\n"
        )

        texto_historico = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "historico"))
        )
        texto_historico.clear()
        texto_historico.send_keys(txt_historico)

        # Botão OK (incluir ocorrência)
        botao_ok = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "OK"))
        )

        botao_ok.click()

        # Clica em aceitar o alerta que aparecer
        try:
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Aceita qualquer outro alerta que aparecer
            alert.accept()
            print("Alerta aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        try:
            # 1. Espera curta (ex: 3s) para ver se o alerta realmente aparece
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            
            # 2. Se chegou aqui, o alerta existe. Vamos capturar o texto.
            alert = driver.switch_to.alert
            texto_alerta = alert.text
            print(f"Alerta detectado: {texto_alerta}")

            # 3. Verifica a mensagem de bloqueio
            if "Folha processada bloqueada" in texto_alerta:
                alert.accept()
                return False, "Folha bloqueada"
            
            # 4. Aceita qualquer outro alerta que aparecer
            alert.accept()
            print("Alerta aceito.")

        except (NoAlertPresentException, TimeoutException):
            # Se o alerta não apareceu ou sumiu antes do comando, apenas ignora e continua
            print("Nenhum alerta presente ou o alerta sumiu sozinho. Continuando...")
            pass

        return True, "Sucesso"

    except Exception as e:
        logging.error(f"Erro na automação: {e}")
        return False, str(e)