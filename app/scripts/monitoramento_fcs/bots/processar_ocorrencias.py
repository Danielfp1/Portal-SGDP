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


def get_element_value_safe(driver, name):
                    try:
                        el = find(driver, (By.NAME, name), retries=1)
                        v = el.get_attribute("value") or el.text or ""
                        return str(v).strip()
                    except Exception:
                        return ""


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
            switch_to_frame(driver, (By.NAME, "principal"))
        except WebDriverException as e:
            logging.exception("Erro ao trocar para frame principal.")
            if exception:
                raise
            return resultados

        # 2) abrir tela de Consulta Ocorrências
        try:
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
        except Exception as e:
            logging.exception("Erro ao acessar tela 'Consulta Ocorrências'.")
            if exception:
                raise
            return resultados
        # 3) preencher CPF
        try:
            send_keys(driver, (By.NAME, "CPF"), cpf)
        except Exception as e:
            logging.exception(f"Erro ao preencher CPF {cpf}.")
            if exception:
                raise
            return resultados
        # 4) clicar consultar
        try:
            click(driver, (By.NAME, "Consultar"))
        except Exception as e:
            logging.exception("Erro ao clicar em Consultar.")
            if exception:
                raise
            return resultados
        # 5) selecionar vínculo (se houver select)
        try:
            select_option(driver, (By.NAME, "codVinculo"), option_value=vinculo)
        except Exception as e:
            logging.exception(f"Erro ao selecionar vínculo {vinculo} para CPF {cpf}: {e}")
            if exception:
                raise
            return resultados
        # 6) executar consulta do vínculo selecionado (botão Consultar novamente)
        try:
            click(driver, (By.XPATH, "/html/body/form/center/table/tbody/tr[5]/td[2]/input"))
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
                    send_keys(driver, (By.NAME, "filtroGridRh"), identificador)
                    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{identificador}']"))
                    click(driver, (By.XPATH, "/html/body/form/center/input[4]"))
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
                    janela_original = driver.current_window_handle
                    switch_to_window(driver, -1)
                except Exception:
                    raise
                # lida com modal/alert que pode aparecer (caso 'Desativado', etc)
                try:
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        logging.info(f"Modal detectado para {identificador}: {alert.text}")
                        alert.accept()
                except Exception as modal_err:
                    logging.warning(f"Erro ao tratar modal para {identificador}: {modal_err}")

                # coleta dados (defensivo)
                dados_coletados = {}
                tipos_dados_encontrados = []

                # tentativa: campos Função Comissionada
                try:
                    found = find(driver, (By.NAME, "txtCodigoTipoOcorrenciaPagtoEspecial"), retries=2, exception=False)
                    dados_fc = None
                    if found is not None:
                        table_0 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[1]"), retries=1, exception=False) or []
                        table_1 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[2]"), retries=1, exception=False) or []
                        table_2 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[3]"), retries=1, exception=False) or []
                        table_3 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[4]"), retries=1, exception=False) or []
                        table_4 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[5]"), retries=1, exception=False) or []
                        table_5 = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[6]"), retries=1, exception=False) or []
                        rows_available = [
                            row[0][1:] if row[0].startswith("\xa0") else row[0]
                            for rows in (table_0, table_1, table_2, table_3, table_4, table_5) for row in rows
                        ]

                        dados_fc = {
                            'cod_tipo_ocorrencia': get_element_value_safe(driver, "txtCodigoTipoOcorrenciaPagtoEspecial") if "Tipo Ocorrência Pagamentos e Deduções Especiais:" in rows_available else "",
                            'nome_tipo_ocorrencia': get_element_value_safe(driver, "txtDescricaoTipoOcorrenciaPagtoEspecial") if "Tipo Ocorrência Pagamentos e Deduções Especiais:" in rows_available else "",
                            'cod_fc': get_element_value_safe(driver, "codigoFuncaoComissionada") if "Função Comissionada/Gratificação" in rows_available else "",
                            'nome_fc': get_element_value_safe(driver, "descricaoFuncaoComissionada") if "Função Comissionada/Gratificação" in rows_available else "",
                            #
                            'nivel_fc': get_element_value_safe(driver, "nivelFuncaoComissionada") if "Nível:" in rows_available else "",
                            #
                            'historico_fc': get_element_value_safe(driver, "historico") if "Histórico:" in rows_available else ""
                        }

                        dados_fc_filtrados = {k: v for k, v in dados_fc.items() if v and v.strip()}
                        if dados_fc_filtrados:
                            dados_coletados.update(dados_fc_filtrados)
                            tipos_dados_encontrados.append("Função Comissionada")
                            logging.info(f"Dados FC coletados para {identificador}: {list(dados_fc_filtrados.keys())}")
                except Exception:
                    raise
                
                try:
                    found = find(driver, (By.NAME, "txtCodgRubrica"), retries=2, exception=False)
                    dados_rubrica = None
                    if found is not None:
                        dados_rubrica = {
                            'cod_rubrica': get_element_value_safe(driver, "txtCodgRubrica") if "Rubrica:" in rows_available else "",
                            'nome_rubrica': get_element_value_safe(driver, "txtdescRubrica") if "Rubrica:" in rows_available else "",
                            'valor_rubrica': get_element_value_safe(driver, "txtValorInformadoRubrica") if "Valor da Parcela:" in rows_available else "",
                            'tipo_rubrica': get_element_value_safe(driver, "txtTipoRubrica") if "Tipo de Rubrica:" in rows_available else "",
                            'observacao_rubrica': get_element_value_safe(driver, "txtObservacaoRubrica")
                        }
                        dados_rubrica = {k: v for k, v in dados_rubrica.items() if v}
                except Exception as e:
                    logging.error(str(e))
                    raise "Erro inesperado no processo de busca de campos de rúbricas."

                if dados_rubrica is not None:
                    dados_coletados.update(dados_rubrica)
                    tipos_dados_encontrados.append("Rubrica")
                    logging.info(f"Dados Rubrica coletados para {identificador}: {list(dados_rubrica.keys())}")

                # tentativa 3: campos genéricos (somente se ainda vazio)
                if not dados_coletados:
                    try:
                        campos_genericos = [
                            "historico", "txtHistorico", "observacao", "txtObservacao",
                            "txtCodigo", "txtDescricao", "txtValor", "txtTipo"
                        ]
                        dados_genericos = {}
                        for campo in campos_genericos:
                            v = get_element_value_safe(driver, campo)
                            if v:
                                dados_genericos[campo] = v
                        if dados_genericos:
                            dados_coletados.update(dados_genericos)
                            tipos_dados_encontrados.append("Dados Genéricos")
                            logging.info(f"Dados genéricos coletados para {identificador}: {list(dados_genericos.keys())}")
                    except Exception:
                        raise

                # montar texto final de detalhes
                detalhes_texto = ""
                if dados_coletados:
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
                    driver.close()
                    driver.switch_to.window(janela_original)
                    switch_to_frame(driver, (By.NAME, "principal"))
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
