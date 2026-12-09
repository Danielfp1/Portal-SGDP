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


def _normalizar_identificadores(identificador):
    """Normaliza o parâmetro identificador (string, int ou lista) em uma lista de identificadores."""
    if identificador is None:
        return []
    if isinstance(identificador, (list, tuple, set)):
        return [str(x).strip() for x in identificador if str(x or "").strip() and str(x).strip() != "-"]
    texto = str(identificador).strip()
    if not texto or texto == "-":
        return []
    for sep in (";", "|", ","):
        if sep in texto:
            itens = [p.strip() for p in texto.split(sep) if p.strip()]
            if itens:
                return itens
    return [texto]


def bot_finalizar_ocorrencia_mseguinte_rhnet(
    processo,
    cpf,
    vinculo,
    tipo_aposentadoria,
    portaria,
    data_fim,
    mes,
    ano,
    identificador=None,
    driver=None,
):
    driver_proprio = False
    try:
        if not data_fim or not parse_data(str(data_fim)):
            return {"success": False, "message": "Data Fim inválida ou não informada."}

        if driver is None:
            driver = iniciar_chrome()
            driver_proprio = True
            driver.maximize_window()

            if not realizar_login(driver):
            # if not realizar_login_portal_antigo(driver):
                logging.error("Login to RHnet failed.")
                return {'success': False, 'message': "Falha no login do RHNet (Expresso)."}

            WebDriverWait(driver, 30).until(EC.any_of(
                EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))
            ))

            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))

            time.sleep(1)

        # 1. CONSULTA E FINALIZA OCORRÊNCIAS NO RHNET (Expresso)
        resultado_rhnet = automate_RHnet_lps(
            processo=processo,
            cpf_number=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_fim=data_fim,
            mes=mes,
            ano=ano,
            identificador=identificador,
            driver=driver
        )

        if not resultado_rhnet.get('success'):
            return resultado_rhnet

        return {
            'success': True,
            'message': resultado_rhnet.get('message', 'Ocorrência(s) finalizada(s) no RHNet com sucesso.'),
            'data': resultado_rhnet.get('data', {})
        }

    except Exception as e:
        logging.error(f"Erro no processo {processo}: {str(e)}")
        return {'success': False, 'message': str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()


def bot_finalizar_ocorrencia_mseguinte_rhnet_lote(processos, mes, ano):
    """Executa a finalização de ocorrências (Mês Seguinte) em lote no RHNet reutilizando a mesma sessão do navegador."""
    resultados = []
    driver = None

    try:
        driver = iniciar_chrome()

        if not realizar_login(driver):
            logging.error("Login to RHnet failed.")
            return {"success": False, "message": "Falha no login do RHNet (Expresso)."}

        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))
        )
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        time.sleep(1)

        for proc in processos:
            processo_num = proc.get("processo")
            try:
                resultado = bot_finalizar_ocorrencia_mseguinte_rhnet(
                    processo=processo_num,
                    cpf=proc.get("cpf"),
                    vinculo=proc.get("vinculo"),
                    tipo_aposentadoria=proc.get("tipo_aposentadoria"),
                    portaria=proc.get("portaria"),
                    data_fim=proc.get("data_fim"),
                    mes=mes,
                    ano=ano,
                    identificador=proc.get("identificador"),
                    driver=driver,
                )
            except Exception as exc:
                logging.exception("Erro ao finalizar ocorrência (mês seguinte) do processo %s no lote", processo_num)
                resultado = {"success": False, "message": str(exc)}

            resultados.append({
                "processo": processo_num,
                "superintendente_id": proc.get("superintendente_id"),
                "success": resultado.get("success", False),
                "message": resultado.get("message", ""),
                "data": resultado.get("data", {}),
            })

        return resultados

    except Exception as e:
        logging.exception("Erro crítico na execução do lote de finalização de ocorrências (mês seguinte)")
        if not resultados:
            return {"success": False, "message": str(e)}
        return resultados
    finally:
        if driver:
            driver.quit()


def automate_RHnet_lps(
    processo,
    cpf_number,
    vinculo,
    tipo_aposentadoria,
    portaria,
    data_fim,
    mes,
    ano,
    identificador=None,
    driver=None,
):
    """Consulta as ocorrências do servidor no RHNet pelo identificador e preenche a Data Fim via botão Alterar."""
    try:
        resultados_ocorrencias = processar_ocorrencias_servidor(
            driver,
            cpf_number,
            vinculo,
            data_fim,
            identificador=identificador,
        )

        if resultados_ocorrencias:
            primeiro_res = resultados_ocorrencias[0]
            msg_res = primeiro_res.get('message', '')

            if not primeiro_res.get('success', False) or "CPF inexistente" in msg_res or "CPF inválido" in msg_res or "sem acesso" in msg_res:
                try:
                    driver.switch_to.default_content()
                except Exception:
                    pass
                return {
                    'success': True if ("CPF inexistente" in msg_res or "CPF inválido" in msg_res or "sem acesso" in msg_res) else False,
                    'message': msg_res,
                    'data': resultados_ocorrencias,
                }

        driver.switch_to.default_content()
        sucesso_geral = all(r.get('success', False) for r in resultados_ocorrencias) if resultados_ocorrencias else True
        mensagens = "; ".join(r.get('message', '') for r in resultados_ocorrencias if r.get('message'))
        return {
            'success': sucesso_geral,
            'message': mensagens or 'Ocorrência(s) finalizada(s) no RHNet com sucesso.',
            'data': resultados_ocorrencias,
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
    if not data_str or str(data_str).strip() in ('-', ''):
        return None
    for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(str(data_str).strip(), fmt).date()
        except ValueError:
            continue
    return None


def processar_ocorrencias_servidor(driver, cpf_number, vinculo, data_fim, identificador=None) -> list[dict]:
    """
    Consulta as ocorrências do servidor no RHNet pelo(s) identificador(es),
    clica no botão By.NAME('Alterar') e preenche diaFimPagamento, mesFimPagamento e anoFimPagamento
    com base na Data Fim informada.
    """
    resultados = []
    identificadores_processados = set()

    dt_fim = parse_data(data_fim)
    if not dt_fim:
        logging.error("Data Fim inválida ou vazia: %s", data_fim)
        return [{'success': False, 'message': 'Data Fim inválida ou não informada.'}]

    dia_fim_str = f"{dt_fim.day:02d}"
    mes_fim_str = f"{dt_fim.month:02d}"
    ano_fim_str = f"{dt_fim.year:04d}"

    identificadores_alvo = _normalizar_identificadores(identificador)
    if not identificadores_alvo:
        return [{'success': False, 'message': 'Identificador da ocorrência não informado.'}]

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
            return [{'success': True, 'message': 'CPF inválido ou sem acesso'}]
        return [{'success': False, 'message': f"Alerta RHNet: {alerta}"}]

    selecionar_vinculo_e_consultar(driver, cpf_number, vinculo)

    for id_alvo in identificadores_alvo:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Filtra o grid de ocorrências pelo identificador
        try:
            filtro_grid = driver.find_element(By.NAME, 'filtroGridRh')
            filtro_grid.clear()
            filtro_grid.send_keys(id_alvo)
            time.sleep(0.3)
        except Exception:
            try:
                driver.execute_script(
                    """
                    var input = document.querySelector('div.dataTables_filter input') || document.querySelector('input[aria-controls]');
                    if (input) {
                        input.value = arguments[0];
                        input.dispatchEvent(new Event('input', { bubbles: true }));
                        input.dispatchEvent(new Event('keyup', { bubbles: true }));
                    }
                    """,
                    id_alvo,
                )
                time.sleep(0.3)
            except Exception:
                pass

        try:
            rows = driver.find_elements(
                By.XPATH,
                '//div[@class="dataTables_scrollBody"]//tbody//tr[not(contains(@style, "display: none"))] | //table//tbody//tr[not(contains(@style, "display: none"))]'
            )
        except Exception:
            rows = []

        alvo_encontrado = None

        for row in rows:
            try:
                cols = row.find_elements(By.TAG_NAME, 'td')
                if len(cols) < 9:
                    continue

                identificador_grid = cols[1].text.strip()
                tipo_ocorrencia_grid = cols[3].text.strip()
                data_inicio = cols[6].text.strip()
                data_termino = cols[7].text.strip()
                data_invalidacao = cols[8].text.strip()

                if not identificador_grid or identificador_grid in identificadores_processados:
                    continue

                if identificador_grid == id_alvo:
                    radio = row.find_element(By.NAME, 'selRegistro')
                    alvo_encontrado = {
                        'identificador': identificador_grid,
                        'tipo': tipo_ocorrencia_grid,
                        'inicio': data_inicio,
                        'termino': data_termino,
                        'invalidacao': data_invalidacao,
                        'radio': radio,
                    }
                    break
            except Exception as e:
                logging.debug("Erro ao inspecionar linha da tabela: %s", e)
                continue

        if not alvo_encontrado:
            resultados.append({
                'success': False,
                'message': f"Ocorrência com identificador {id_alvo} não encontrada no RHNet.",
                'identificador': id_alvo,
            })
            continue

        identificadores_processados.add(alvo_encontrado['identificador'])
        janela_principal = driver.current_window_handle

        try:
            # 1. Seleciona o radio button (selRegistro) da ocorrência
            alvo_encontrado['radio'].click()
            time.sleep(0.5)

            # 2. Clica no botão By.NAME("Alterar")
            btn_alterar = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.NAME, "Alterar"))
            )
            btn_alterar.click()
            time.sleep(1)

            detectar_e_aceitar_alerta(driver)

            # 3. Aguarda e muda o foco para a janela de alteração (caso abra nova janela)
            try:
                WebDriverWait(driver, 10).until(lambda d: len(d.window_handles) > 1)
                novas_janelas = [w for w in driver.window_handles if w != janela_principal]
                if novas_janelas:
                    driver.switch_to.window(novas_janelas[-1])
            except TimeoutException:
                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "principal"))

            # 4. Preenche diaFimPagamento, mesFimPagamento e anoFimPagamento
            el_dia_fim = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.NAME, "diaFimPagamento"))
            )
            el_dia_fim.clear()
            el_dia_fim.send_keys(dia_fim_str)

            el_mes_fim = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.NAME, "mesFimPagamento"))
            )
            el_mes_fim.clear()
            el_mes_fim.send_keys(mes_fim_str)

            el_ano_fim = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.NAME, "anoFimPagamento"))
            )
            el_ano_fim.clear()
            el_ano_fim.send_keys(ano_fim_str)

            time.sleep(0.5)

            # 5. Trata eventual alerta e fecha a janela secundária se houver
            detectar_e_aceitar_alerta(driver)

            if len(driver.window_handles) > 1 and driver.current_window_handle != janela_principal:
                try:
                    driver.close()
                except Exception:
                    pass
                driver.switch_to.window(janela_principal)
                time.sleep(0.5)

            resultados.append({
                'success': True,
                'message': (
                    f"Ocorrência '{alvo_encontrado['tipo']}' (ID: {alvo_encontrado['identificador']}) "
                    f"preenchida com Data Fim {dia_fim_str}/{mes_fim_str}/{ano_fim_str} com sucesso."
                ),
                'identificador': alvo_encontrado['identificador'],
            })

            # Se houver mais identificadores na lista, reconsulta o CPF e vínculo para atualizar o grid
            if len(identificadores_alvo) > 1:
                preencher_cpf(driver, cpf_number)
                click(driver, (By.NAME, "Consultar"))
                detectar_e_aceitar_alerta(driver)
                selecionar_vinculo_e_consultar(driver, cpf_number, vinculo)

        except Exception as e:
            try:
                if len(driver.window_handles) > 1 and driver.current_window_handle != janela_principal:
                    driver.close()
                driver.switch_to.window(janela_principal)
            except Exception:
                pass

            logging.error("Erro ao alterar ocorrência %s: %s", alvo_encontrado.get('identificador'), e)
            resultados.append({
                'success': False,
                'message': f"Erro ao finalizar ocorrência {alvo_encontrado.get('identificador')}: {str(e)}",
                'identificador': alvo_encontrado.get('identificador'),
            })
            break

    if not resultados:
        return [{'success': False, 'message': "Nenhuma ocorrência encontrada com o(s) identificador(es) informado(s)."}]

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
