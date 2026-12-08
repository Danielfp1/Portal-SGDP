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
    Tenta fazer login no RHNet até 3 vezes; na última falha, levanta o erro.
    """
    for tentativa in range(1, 4):
        driver = None
        try:
            driver = iniciar_chrome()
            realizar_login_portal_antigo(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
            return driver

        except Exception as e:
            logging.error(f"Erro ao acessar o sistema (tentativa {tentativa} de 3): {e}")
            # Fecha o Chrome da tentativa que falhou para não acumular janelas
            finalizar_driver(driver)
            if tentativa == 3:
                raise
            time.sleep(3)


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
                janela_original = driver.current_window_handle
                janelas_antes = len(driver.window_handles)
                try:
                    # clica no checkbox ao lado do td que contém o texto do identificador
                    send_keys(driver, (By.NAME, "filtroGridRh"), identificador)
                    click(driver, (By.XPATH, f"//input[@name='selRegistro' and @value='{identificador}']"))
                    # Segundo botão "Consultar" da tela (o primeiro é o da busca), como no bot anterior;
                    # o XPath posicional /html/body/form/center/input[4] dava "element not interactable"
                    botoes_consultar = driver.find_elements(By.NAME, "Consultar")
                    botoes_consultar[1 if len(botoes_consultar) > 1 else 0].click()
                    # Espera a janela de detalhes abrir; sem isso o bot seguia na janela principal e a fechava
                    WebDriverWait(driver, 10).until(lambda d: len(d.window_handles) > janelas_antes)
                except Exception as e:
                    logging.warning(f"Não foi possível abrir a ocorrência {identificador}: {e}")
                    resultados[ str(identificador) ] = {
                        "tipos_dados": ["Erro Geral"],
                        "erro": f"Não foi possível abrir ocorrência: {str(e)}",
                        "detalhes_texto": ""
                    }
                    # tentar continuar com próximo identificador
                    continue
                # troca para a janela de detalhes (a que não é a principal)
                driver.switch_to.window([janela for janela in driver.window_handles if janela != janela_original][-1])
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

                # Espera a tela de detalhes carregar (a janela nova começa em branco)
                WebDriverWait(driver, 10).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                    and d.find_elements(By.CSS_SELECTOR, "body > form > center > table")
                )

                # Rótulos (1ª coluna das tabelas) e valores dos campos da tela, numa chamada só: a tela tem de 4 a 6
                # tabelas e nem sempre tem todos os campos, e procurar um que não existe custava ~3 s cada
                tela = driver.execute_script("""
                    const rotulos = Array.from(document.querySelectorAll('body > form > center > table tr'))
                        .map(tr => tr.querySelector('td'))
                        .filter(td => td)
                        .map(td => td.innerText.replace(/^\\u00a0/, ''));
                    const campos = {};
                    document.querySelectorAll('input[name], textarea[name], select[name]').forEach(e => {
                        if (!(e.name in campos)) campos[e.name] = (e.value || '').trim();
                    });
                    return {rotulos: rotulos, campos: campos};
                """)
                rows_available = tela["rotulos"]
                campos = tela["campos"]

                # tentativa: campos Função Comissionada
                if "txtCodigoTipoOcorrenciaPagtoEspecial" in campos:
                    dados_fc = {
                        'cod_tipo_ocorrencia': campos.get("txtCodigoTipoOcorrenciaPagtoEspecial", "") if "Tipo Ocorrência Pagamentos e Deduções Especiais:" in rows_available else "",
                        'nome_tipo_ocorrencia': campos.get("txtDescricaoTipoOcorrenciaPagtoEspecial", "") if "Tipo Ocorrência Pagamentos e Deduções Especiais:" in rows_available else "",
                        'cod_fc': campos.get("codigoFuncaoComissionada", "") if "Função Comissionada/Gratificação" in rows_available else "",
                        'nome_fc': campos.get("descricaoFuncaoComissionada", "") if "Função Comissionada/Gratificação" in rows_available else "",
                        'nivel_fc': campos.get("nivelFuncaoComissionada", "") if "Nível:" in rows_available else "",
                        'historico_fc': campos.get("historico", "") if "Histórico:" in rows_available else ""
                    }

                    dados_fc_filtrados = {k: v for k, v in dados_fc.items() if v and v.strip()}
                    if dados_fc_filtrados:
                        dados_coletados.update(dados_fc_filtrados)
                        tipos_dados_encontrados.append("Função Comissionada")
                        logging.info(f"Dados FC coletados para {identificador}: {list(dados_fc_filtrados.keys())}")

                # tentativa: campos de rubrica
                if "txtCodgRubrica" in campos:
                    dados_rubrica = {
                        'cod_rubrica': campos.get("txtCodgRubrica", "") if "Rubrica:" in rows_available else "",
                        'nome_rubrica': campos.get("txtdescRubrica", "") if "Rubrica:" in rows_available else "",
                        'valor_rubrica': campos.get("txtValorInformadoRubrica", "") if "Valor da Parcela:" in rows_available else "",
                        'tipo_rubrica': campos.get("txtTipoRubrica", "") if "Tipo de Rubrica:" in rows_available else "",
                        'observacao_rubrica': campos.get("txtObservacaoRubrica", "")
                    }
                    dados_rubrica = {k: v for k, v in dados_rubrica.items() if v}
                    dados_coletados.update(dados_rubrica)
                    tipos_dados_encontrados.append("Rubrica")
                    logging.info(f"Dados Rubrica coletados para {identificador}: {list(dados_rubrica.keys())}")

                # tentativa 3: campos genéricos (somente se ainda vazio)
                if not dados_coletados:
                    campos_genericos = [
                        "historico", "txtHistorico", "observacao", "txtObservacao",
                        "txtCodigo", "txtDescricao", "txtValor", "txtTipo"
                    ]
                    dados_genericos = {campo: campos[campo] for campo in campos_genericos if campos.get(campo)}
                    if dados_genericos:
                        dados_coletados.update(dados_genericos)
                        tipos_dados_encontrados.append("Dados Genéricos")
                        logging.info(f"Dados genéricos coletados para {identificador}: {list(dados_genericos.keys())}")

                # montar texto final de detalhes
                detalhes_texto = ""
                if dados_coletados:
                    # Mesmo formato do bot antigo ("chave: valor | chave: valor"), que é o que a API lê
                    detalhes_texto = " | ".join([f"{k}: {v}" for k, v in dados_coletados.items()])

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

            except Exception as ident_e:
                logging.exception(f"Erro processando identificador {identificador}: {ident_e}")
                resultados[str(identificador)] = {
                    'tipos_dados': ['Erro Geral'],
                    'erro': str(ident_e),
                    'detalhes_texto': ""
                }
                continue  # prossiga com próximo identificador

            finally:
                # Fecha a janela de detalhes (se abriu, mesmo com erro) e volta para a principal, que nunca é fechada
                try:
                    for janela in driver.window_handles:
                        if janela != janela_original:
                            driver.switch_to.window(janela)
                            driver.close()
                    driver.switch_to.window(janela_original)
                    switch_to_frame(driver, (By.NAME, "principal"))
                except Exception as e:
                    logging.warning(f"Erro ao fechar detalhes/voltar para principal para {identificador}: {e}")
                    # não interrompe loop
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
        # Sem login não há resultado: as ocorrências ficam em PROCESSANDO e voltam no próximo lote,
        # em vez de virarem ERRO (que não é reprocessado)
        logging.exception("Falha ao iniciar driver no worker; grupos ficam para o próximo lote.")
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
