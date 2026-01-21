import logging
import threading
import time
import sys
import os
from typing import List, Dict, Any
from selenium.common.exceptions import TimeoutException, WebDriverException

from app.config.db import db
from app.utils.multiprocessing_utils import criar_threads
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.rhnet_utils import acessar_rhnet

def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """
    login_sucesso = False
    while not login_sucesso:
        try: 

            driver = iniciar_chrome()
            realizar_login_portal_antigo(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
            login_sucesso = True

        except Exception as e:
            logging.error(f"Erro ao acessar o sistema: {e}")
            time.sleep(3)
            continue

    return driver


def finalizar_driver(driver):
    """
    Fecha as janelas abertas e limpar o driver.
    """
    try:
        driver.quit()
    except:
        pass
    finally:
        driver = None

    return driver


def consultar_ocorrencias(driver, row: dict, exception: bool = True) -> Dict[str, Any]:
    """
    Versão adaptada da função original em scripts/monitoramento_fcs/bots/consultar_detalhes.py
    Entrada row: {"cpf": "...", "vinculo": 12345, "identificadores": ["id1","id2", ...]}
    Retorna dict { identificador: { 'tipos_dados': [...], 'dados_coletados': {...}, 'detalhes_texto': '...' } }
    """
    cpf = row.get("cpf")
    vinculo = row.get("vinculo")
    identificadores = row.get("identificadores", []) or []

    resultados = {}

    try:
        # 1) garantir frame/tela de consulta
        try:
            driver.switch_to.default_content()
            if switch_to_frame:
                switch_to_frame(driver, (By.NAME, "principal"))
            else:
                # fallback: procurar iframe por name
                try:
                    iframe = driver.find_element(By.NAME, "principal")
                    driver.switch_to.frame(iframe)
                except Exception:
                    pass
        except WebDriverException as e:
            logging.exception("Erro ao trocar para frame principal.")
            if exception:
                raise
            return resultados

        # 2) abrir tela de Consulta Ocorrências
        try:
            if click_on_invisible_element:
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
            else:
                el = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="Consulta Ocorrências"]')))
                el.click()
        except Exception as e:
            logging.exception("Erro ao acessar tela 'Consulta Ocorrências'.")
            if exception:
                raise
            return resultados

        # 3) preencher CPF
        try:
            if send_keys:
                send_keys(driver, (By.NAME, "CPF"), cpf)
            else:
                el = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, "CPF")))
                el.clear()
                el.send_keys(cpf)
        except Exception as e:
            logging.exception(f"Erro ao preencher CPF {cpf}.")
            if exception:
                raise
            return resultados

        # 4) clicar consultar
        try:
            if click:
                click(driver, (By.NAME, "Consultar"))
            else:
                btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.NAME, "Consultar")))
                btn.click()
        except Exception as e:
            logging.exception("Erro ao clicar em Consultar.")
            if exception:
                raise
            return resultados

        # 5) selecionar vínculo (se houver select)
        try:
            select_element = WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.NAME, "codVinculo")))
            # se select habilitado, tentar selecionar via script (robusto)
            try:
                if select_element.is_enabled():
                    script = f"""
                        try {{
                            var select = arguments[0];
                            var option = select.querySelector('option[value="{vinculo}"]');
                            if (option) {{
                                select.value = "{vinculo}";
                                var events = ['change','input','click'];
                                events.forEach(function(e) {{ select.dispatchEvent(new Event(e, {{ bubbles: true }})); }});
                                return true;
                            }}
                            return false;
                        }} catch (e) {{ return false; }}
                    """
                    success = driver.execute_script(script, select_element)
                    if not success:
                        # fallback: iterar opções e setar manualmente
                        try:
                            options = select_element.find_elements(By.TAG_NAME, "option")
                            found = False
                            for opt in options:
                                if opt.get_attribute("value") == str(vinculo):
                                    opt.click()
                                    found = True
                                    break
                            if not found:
                                raise Exception("Opção de vínculo não encontrada")
                        except Exception as inner:
                            if exception:
                                raise Exception(f"Vínculo {vinculo} não encontrado para CPF {cpf}.")
                            return resultados
                    # valida valor selecionado
                    selected_value = driver.execute_script("return arguments[0].value;", select_element)
                    if str(selected_value) != str(vinculo):
                        # tenta lidar com alertas
                        try:
                            if alert_is_present and alert_is_present(driver):
                                alert = driver.switch_to.alert
                                alert.accept()
                        except Exception:
                            pass
                        if exception:
                            raise Exception(f"Não foi possível selecionar o vínculo {vinculo} para CPF {cpf}.")
                        return resultados
            except TimeoutException:
                # select pode não existir (caso de único vínculo) — segue em frente
                pass
        except TimeoutException:
            # não encontrou select dentro do tempo -> pode ser que não exista, segue
            pass
        except Exception as e:
            logging.exception(f"Erro ao selecionar vínculo {vinculo} para CPF {cpf}: {e}")
            if exception:
                raise
            return resultados

        # 6) executar consulta do vínculo selecionado (botão Consultar novamente)
        try:
            if click:
                click(driver, (By.NAME, "Consultar"))
            else:
                btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.NAME, "Consultar")))
                btn.click()
        except Exception as e:
            logging.exception("Erro ao confirmar consulta do vínculo.")
            if exception:
                raise
            return resultados

        # 7) iterar identificadores e coletar detalhes
        for identificador in identificadores:
            try:
                # localiza linha/checkbox correspondente ao identificador e abre
                try:
                    # clica no checkbox ao lado do td que contém o texto do identificador
                    xpath_checkbox = f'//td[contains(text(), "{identificador}")]/preceding-sibling::td/input'
                    if click:
                        click(driver, (By.XPATH, xpath_checkbox))
                    else:
                        cb = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, xpath_checkbox)))
                        cb.click()

                    # clica no segundo botão "Consultar" (index 1)
                    btns = driver.find_elements(By.NAME, "Consultar")
                    if len(btns) >= 2:
                        btns[1].click()
                    else:
                        # fallback: tenta clicar no botão visível
                        if click:
                            click(driver, (By.NAME, "Consultar"))
                except Exception as e:
                    logging.warning(f"Não foi possível abrir a ocorrência {identificador}: {e}")
                    resultados[ str(identificador) ] = {
                        "tipos_dados": ["Erro Geral"],
                        "erro": f"Não foi possível abrir ocorrência: {str(e)}",
                        "detalhes_texto": ""
                    }
                    # tentar continuar com próximo identificador
                    continue

                # troca para nova janela (detalhes) - espera janela
                try:
                    switch_to_window(driver, -1)
                except Exception:
                    # fallback: esperar um pouco e tentar
                    time.sleep(0.5)
                    try:
                        switch_to_window(driver, -1)
                    except Exception:
                        pass

                # lida com modal/alert que pode aparecer (caso 'Desativado', etc)
                try:
                    WebDriverWait(driver, 2).until(EC.alert_is_present())
                    alert = driver.switch_to.alert
                    logging.info(f"Modal detectado para {identificador}: {alert.text}")
                    alert.accept()
                except TimeoutException:
                    pass
                except Exception as modal_err:
                    logging.warning(f"Erro ao tratar modal para {identificador}: {modal_err}")

                # coleta dados (defensivo)
                dados_coletados = {}
                tipos_dados_encontrados = []

                def get_element_value_safe(name):
                    try:
                        el = driver.find_element(By.NAME, name)
                        v = el.get_attribute("value") or el.text or ""
                        return str(v).strip()
                    except Exception:
                        return ""

                # tentativa 1: campos Função Comissionada
                try:
                    WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, "txtCodigoTipoOcorrenciaPagtoEspecial")))
                    dados_fc = {
                        'cod_tipo_ocorrencia': get_element_value_safe("txtCodigoTipoOcorrenciaPagtoEspecial"),
                        'nome_tipo_ocorrencia': get_element_value_safe("txtDescricaoTipoOcorrenciaPagtoEspecial"),
                        'cod_fc': get_element_value_safe("codigoFuncaoComissionada"),
                        'nome_fc': get_element_value_safe("descricaoFuncaoComissionada"),
                        'nivel_fc': get_element_value_safe("nivelFuncaoComissionada"),
                        'historico_fc': get_element_value_safe("historico")
                    }
                    dados_fc_filtrados = {k: v for k, v in dados_fc.items() if v and v.strip()}
                    if dados_fc_filtrados:
                        dados_coletados.update(dados_fc_filtrados)
                        tipos_dados_encontrados.append("Função Comissionada")
                        logging.info(f"Dados FC coletados para {identificador}: {list(dados_fc_filtrados.keys())}")
                except Exception:
                    # ignora e tenta próximo bloco
                    pass

                # tentativa 2: campos Rubrica
                try:
                    WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, "txtCodgRubrica")))
                    dados_rubrica = {
                        'cod_rubrica': get_element_value_safe("txtCodgRubrica"),
                        'nome_rubrica': get_element_value_safe("txtdescRubrica"),
                        'valor_rubrica': get_element_value_safe("txtValorInformadoRubrica"),
                        'tipo_rubrica': get_element_value_safe("txtTipoRubrica"),
                        'observacao_rubrica': get_element_value_safe("txtObservacaoRubrica")
                    }
                    dados_rubrica_filtrados = {k: v for k, v in dados_rubrica.items() if v and v.strip()}
                    if dados_rubrica_filtrados:
                        dados_coletados.update(dados_rubrica_filtrados)
                        tipos_dados_encontrados.append("Rubrica")
                        logging.info(f"Dados Rubrica coletados para {identificador}: {list(dados_rubrica_filtrados.keys())}")
                except Exception:
                    pass

                # tentativa 3: campos genéricos (somente se ainda vazio)
                if not dados_coletados:
                    try:
                        campos_genericos = [
                            "historico", "txtHistorico", "observacao", "txtObservacao",
                            "txtCodigo", "txtDescricao", "txtValor", "txtTipo"
                        ]
                        dados_genericos = {}
                        for campo in campos_genericos:
                            v = get_element_value_safe(campo)
                            if v:
                                dados_genericos[campo] = v
                        if dados_genericos:
                            dados_coletados.update(dados_genericos)
                            tipos_dados_encontrados.append("Dados Genéricos")
                            logging.info(f"Dados genéricos coletados para {identificador}: {list(dados_genericos.keys())}")
                    except Exception:
                        pass

                # montar texto final de detalhes
                detalhes_texto = ""
                if dados_coletados:
                    try:
                        detalhes_texto = " | ".join([f"{k}: {v}" for k, v in dados_coletados.items()])
                    except Exception:
                        detalhes_texto = str(dados_coletados)

                    resultados[str(identificador)] = {
                        'tipos_dados': tipos_dados_encontrados,
                        'dados_coletados': dados_coletados,
                        'detalhes_texto': detalhes_texto
                    }
                else:
                    resultados[str(identificador)] = {
                        'tipos_dados': [],
                        'dados_coletados': {},
                        'detalhes_texto': ""
                    }

                # fechar modal/janela de detalhes e voltar
                try:
                    # botão ok fechar - se não existir, fecha a janela
                    try:
                        if click:
                            click(driver, (By.NAME, 'ok'))
                        else:
                            ok_btn = driver.find_element(By.NAME, 'ok')
                            ok_btn.click()
                    except Exception:
                        # tenta voltar para a janela principal
                        try:
                            driver.switch_to.window(driver.window_handles[0])
                        except Exception:
                            pass

                    # volta para janela principal e frame
                    try:
                        switch_to_window(driver, 0)
                    except Exception:
                        try:
                            driver.switch_to.window(driver.window_handles[0])
                        except Exception:
                            pass
                    try:
                        if switch_to_frame:
                            switch_to_frame(driver, (By.NAME, "principal"))
                        else:
                            iframe = driver.find_element(By.NAME, "principal")
                            driver.switch_to.frame(iframe)
                    except Exception:
                        pass

                except Exception as e:
                    logging.warning(f"Erro ao fechar detalhes/voltar para principal para {identificador}: {e}")
                    # não interrompe loop

            except Exception as ident_e:
                logging.exception(f"Erro processando identificador {identificador}: {ident_e}")
                resultados[str(identificador)] = {
                    'tipos_dados': ['Erro Geral'],
                    'erro': str(ident_e),
                    'detalhes_texto': ""
                }
                # tenta garantir que voltamos para janela principal
                try:
                    switch_to_window(driver, 0)
                    if switch_to_frame:
                        switch_to_frame(driver, (By.NAME, "principal"))
                except Exception:
                    pass
                continue  # prossiga com próximo identificador

        # fim do for identificadores
        return resultados

    except Exception as e:
        logging.exception(f"Erro geral em consultar_ocorrencias (cpf={cpf}, vinculo={vinculo}): {e}")
        if exception:
            raise
        return resultados


def _worker_processar_grupos(grupos: List[Dict], resultados_shared: list, lock: threading.Lock):
    """
    Worker que roda em cada thread: abre um driver, processa todos os grupos passados e fecha driver.
    Adiciona resultados na lista compartilhada (protegida por lock).
    """
    driver = None
    try:
        driver = iniciar_driver()  # sua função existente - faz login e deixa pronto
    except Exception as e:
        logging.exception("Falha ao iniciar driver no worker; marcando todos os grupos como ERRO.")
        # marcar todos os id_fila dos grupos como ERRO e sair
        with lock:
            for g in grupos:
                for id_fila in g.get("id_fila", []):
                    resultados_shared.append({
                        "id": id_fila,
                        "status": "ERRO",
                        "erro": f"Falha ao iniciar driver: {str(e)}"
                    })
        return

    # se driver inicializou, processa cada grupo
    for g in grupos:
        try:
            cpf = g.get("cpf")
            vinculo = g.get("vinculo")
            identificadores = g.get("identificadores", []) or []
            ids_fila = g.get("id_fila", []) or []

            # garante formato
            if not cpf or not identificadores or not ids_fila:
                # marca todos como erro se falta dados essenciais
                with lock:
                    for id_f in ids_fila:
                        resultados_shared.append({
                            "id": id_f,
                            "status": "ERRO",
                            "erro": "Dados insuficientes (cpf/identificadores/id_fila)."
                        })
                continue

            # prepara row no formato que sua função consultar_ocorrencias espera
            row = {
                "cpf": cpf,
                "vinculo": vinculo,
                "identificadores": identificadores
            }

            # chama a função que faz a automação (pode retornar dict identificador->dados)
            detalhes = {}
            try:
                detalhes = consultar_ocorrencias(driver, row, exception=False) or {}
            except Exception as e:
                logging.exception(f"Erro ao consultar ocorrências para cpf={cpf}, vinculo={vinculo}: {e}")
                detalhes = None

            # Se detalhes for dict com chaves por identificador -> mapeia individualmente
            if isinstance(detalhes, dict) and detalhes:
                # mapeia identificadores <-> id_fila por índice, defensivamente
                n = min(len(identificadores), len(ids_fila))
                # se houver mismatch, para as a partir de n tratamos como erro
                for idx in range(n):
                    ident = identificadores[idx]
                    id_f = ids_fila[idx]
                    det = detalhes.get(ident)
                    if det and isinstance(det, dict) and det.get("detalhes_texto"):
                        status = "SUCESSO"
                        result = {
                            "id": id_f,
                            "status": status,
                            "detalhes_texto": det.get("detalhes_texto")
                        }
                    else:
                        # não encontrou detalhe específico -> marca erro mas inclui qualquer texto disponível
                        status = "ERRO"
                        result = {
                            "id": id_f,
                            "status": status,
                            "detalhes_texto": (det.get("detalhes_texto") if isinstance(det, dict) else None)
                        }
                    with lock:
                        resultados_shared.append(result)

                # se houver ids_fila a mais (mismatch), marca-os como ERRO
                if len(ids_fila) > n:
                    with lock:
                        for id_f in ids_fila[n:]:
                            resultados_shared.append({
                                "id": id_f,
                                "status": "ERRO",
                                "erro": "Mismatch entre identificadores e id_fila."
                            })
                # se houver identificadores a mais, ignoramos (não temos id_fila para mapear)
            else:
                # detalhes vazios ou erro na coleta -> marca todos ids_fila deste grupo como ERRO
                with lock:
                    for id_f in ids_fila:
                        resultados_shared.append({
                            "id": id_f,
                            "status": "ERRO",
                            "erro": "Nenhum detalhe coletado (falha na consulta ou retorno vazio)."
                        })

        except Exception as e:
            logging.exception(f"Erro geral ao processar grupo (cpf={g.get('cpf')}): {e}")
            with lock:
                for id_f in g.get("id_fila", []):
                    resultados_shared.append({
                        "id": id_f,
                        "status": "ERRO",
                        "erro": f"Erro interno no processamento: {str(e)}"
                    })
            # continua para próximo grupo

    # finaliza driver do worker
    try:
        if driver:
            finalizar_driver(driver)
    except Exception:
        pass


def processar_lote(ocorrencias: List[Dict], num_threads: int = 1) -> List[Dict]:
    """
    Processa o lote que veio do backend. Cada item do lote tem:
      { "cpf": "...", "vinculo": 12345, "identificadores": [...], "id_fila": [...] }

    Retorna lista de resultados:
      [ { "id": <id_fila>, "status": "SUCESSO"|"ERRO", "detalhes_texto"?: "...", "erro"?: "..." }, ...]
    """

    logging.info(f"Iniciando processamento de lote com {len(ocorrencias)} grupos (num_threads={num_threads}).")
    resultados_shared = []
    lock = threading.Lock()

    # Se não paralelizar, apenas processa na mesma thread (num_threads = 1)
    if not num_threads or num_threads <= 1:
        _worker_processar_grupos(ocorrencias, resultados_shared, lock)
    else:
        criar_threads(_worker_processar_grupos, ocorrencias, num_threads, args={"resultados_shared": resultados_shared, "lock": lock})


    logging.info("Processamento do lote finalizado.")

    return resultados_shared
