import logging
import os
import re
import time
import pandas as pd

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.utils.selenium_utils import (
    iniciar_chrome,
    click_on_invisible_element,
    switch_to_frame,
)
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo


def _normalizar_cpf_digitos(valor) -> str:
    if valor is None:
        return ""
    s = str(valor).strip()
    # Caso o Excel/pandas tenha convertido um CPF numérico para float (ex: "4164859105.0")
    if s.endswith(".0"):
        s = s[:-2]
    digitos = re.sub(r"\D", "", s)
    if 0 < len(digitos) < 11:
        digitos = digitos.zfill(11)
    return digitos


def _obter_pasta_downloads() -> str:
    return os.path.join(os.path.expanduser("~"), "Downloads")


def _aguardar_download_relatorio(caminho_arquivo: str, timeout: int = 120) -> str:
    inicio = time.time()
    while time.time() - inicio < timeout:
        if os.path.exists(caminho_arquivo) and not os.path.exists(caminho_arquivo + ".crdownload"):
            try:
                if os.path.getsize(caminho_arquivo) > 0:
                    time.sleep(0.5)
                    return caminho_arquivo
            except OSError:
                pass
        time.sleep(1)
    raise TimeoutError(f"Tempo esgotado aguardando o download de {caminho_arquivo}.")


def _extrair_bloqueados_de_linhas(linhas: list[list[str]]) -> dict[str, dict]:
    """
    Recebe uma matriz de strings (linhas x colunas) extraída da planilha e
    retorna {cpf_11_digitos: {cpf, cpf_digits, nome, situacao_pagamento, motivo_bloqueio, historico}}.
    """
    bloqueados_por_cpf = {}
    header_idx = None
    col_map = {}

    for idx, row in enumerate(linhas):
        valores = [str(v).strip() for v in row]
        valores_lower = [v.lower() for v in valores]
        if "cpf" in valores_lower and any("situa" in v or "nome" in v for v in valores_lower):
            header_idx = idx
            for col_i, nome_col in enumerate(valores_lower):
                if nome_col == "cpf":
                    col_map["cpf"] = col_i
                elif nome_col == "nome":
                    col_map["nome"] = col_i
                elif "situa" in nome_col:
                    col_map["situacao"] = col_i
                elif "motivo" in nome_col:
                    col_map["motivo"] = col_i
                elif "hist" in nome_col:
                    col_map["historico"] = col_i
            break

    if header_idx is not None and "cpf" in col_map:
        for row in linhas[header_idx + 1 :]:
            vals = [str(v).strip() for v in row]
            cpf_idx = col_map["cpf"]
            if cpf_idx >= len(vals):
                continue
            cpf_raw = vals[cpf_idx]
            if not cpf_raw or cpf_raw.lower() in ("nan", "none"):
                continue
            cpf_digits = _normalizar_cpf_digitos(cpf_raw)
            if len(cpf_digits) != 11:
                continue

            situacao = (
                vals[col_map["situacao"]]
                if "situacao" in col_map and col_map["situacao"] < len(vals)
                else "Bloqueado"
            )
            if not situacao or "bloqueado" in situacao.lower():
                bloqueados_por_cpf[cpf_digits] = {
                    "cpf": cpf_raw,
                    "cpf_digits": cpf_digits,
                    "nome": vals[col_map.get("nome", 0)] if col_map.get("nome", 0) < len(vals) else "",
                    "situacao_pagamento": "Bloqueado",
                    "motivo_bloqueio": vals[col_map["motivo"]] if "motivo" in col_map and col_map["motivo"] < len(vals) else "",
                    "historico": vals[col_map["historico"]] if "historico" in col_map and col_map["historico"] < len(vals) else "",
                }

    # Se não encontrou pelo cabeçalho, varre linha a linha procurando CPF (formato 000.000.000-00 ou 11 dígitos na 2ª coluna)
    if not bloqueados_por_cpf:
        padrao_cpf = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
        for row in linhas:
            vals = [str(v).strip() for v in row]
            if len(vals) < 2:
                continue
            # Ignora linha de cabeçalho ou onde a 2ª coluna é o próprio Código Usuário
            cpf_candidato = vals[1]
            if not padrao_cpf.search(cpf_candidato) and not (cpf_candidato.isdigit() and 9 <= len(cpf_candidato) <= 11):
                continue
            cpf_digits = _normalizar_cpf_digitos(cpf_candidato)
            if len(cpf_digits) != 11:
                continue
            situacao = vals[5] if len(vals) > 5 else "Bloqueado"
            if not situacao or "bloqueado" in situacao.lower():
                bloqueados_por_cpf[cpf_digits] = {
                    "cpf": cpf_candidato,
                    "cpf_digits": cpf_digits,
                    "nome": vals[0],
                    "situacao_pagamento": "Bloqueado",
                    "motivo_bloqueio": vals[7] if len(vals) > 7 else "",
                    "historico": vals[8] if len(vals) > 8 else "",
                }

    return bloqueados_por_cpf


def _ler_cpfs_bloqueados_planilha(caminho_arquivo: str) -> dict[str, dict]:
    """
    Lê o arquivo RelPlanilhaPagamento.xls gerado pelo RHNet usando pandas/openpyxl/lxml/csv/binário
    e retorna um dicionário {cpf_11_digitos: {situacao_pagamento, motivo_bloqueio, historico, nome, cpf}}.
    """
    import csv

    # 1. Tenta ler como Excel (.xlsx / .xls) via pandas (openpyxl / padrão)
    for engine in ("openpyxl", None):
        try:
            kwargs = {"header": None, "dtype": str}
            if engine:
                kwargs["engine"] = engine
            df = pd.read_excel(caminho_arquivo, **kwargs)
            if df is not None and not df.empty:
                df = df.fillna("")
                linhas = df.astype(str).values.tolist()
                res = _extrair_bloqueados_de_linhas(linhas)
                if res:
                    logging.info(f"RelPlanilhaPagamento.xls lido via pandas.read_excel (engine={engine}): {len(res)} bloqueados.")
                    return res
        except Exception:
            pass

    # 2. Tenta ler como HTML (muito comum em relatórios .xls do RHNet) via pandas com flavor lxml
    for enc in ("utf-8", "latin-1", "cp1252"):
        for flavor in ("lxml", None):
            try:
                kwargs = {"encoding": enc, "converters": {i: str for i in range(20)}}
                if flavor:
                    kwargs["flavor"] = flavor
                tabelas = pd.read_html(caminho_arquivo, **kwargs)
                for df in tabelas or []:
                    df = df.fillna("")
                    linhas = df.astype(str).values.tolist()
                    res = _extrair_bloqueados_de_linhas(linhas)
                    if res:
                        logging.info(f"RelPlanilhaPagamento.xls lido via pandas.read_html ({enc}, flavor={flavor}): {len(res)} bloqueados.")
                        return res
            except Exception:
                pass

    # 3. Tenta ler como CSV/TSV via pandas (pulando as 6 primeiras linhas de título do RHNet)
    for enc in ("utf-8-sig", "latin-1", "cp1252"):
        for sep in (",", "\t", ";"):
            for skip in (6, 0):
                try:
                    df = pd.read_csv(
                        caminho_arquivo,
                        sep=sep,
                        skiprows=skip,
                        header=None,
                        dtype=str,
                        encoding=enc,
                        engine="python",
                        on_bad_lines="skip",
                    )
                    if df is not None and not df.empty:
                        df = df.fillna("")
                        linhas = df.astype(str).values.tolist()
                        res = _extrair_bloqueados_de_linhas(linhas)
                        if res:
                            logging.info(f"RelPlanilhaPagamento.xls lido via pandas.read_csv (enc={enc}, sep={repr(sep)}, skip={skip}): {len(res)} bloqueados.")
                            return res
                except Exception:
                    pass

    # 4. Tenta ler como texto CSV / TSV usando csv.reader
    for enc in ("utf-8-sig", "latin-1", "cp1252"):
        try:
            with open(caminho_arquivo, "r", encoding=enc, errors="replace") as f:
                conteudo = f.read()
            if not conteudo.strip():
                continue

            for sep in (",", "\t", ";"):
                linhas = list(csv.reader(conteudo.splitlines(), delimiter=sep))
                res = _extrair_bloqueados_de_linhas(linhas)
                if res:
                    logging.info(f"RelPlanilhaPagamento.xls lido via csv.reader (enc={enc}, sep={repr(sep)}): {len(res)} bloqueados.")
                    return res
        except Exception:
            pass

    # 5. Fallback direto sobre os bytes do arquivo (.xls BIFF8 / XML / HTML / Texto):
    # Como o relatório já é emitido filtrando sitPagto='B' (apenas Bloqueados),
    # extrai diretamente todos os CPFs formatados (000.000.000-00) presentes na planilha.
    try:
        with open(caminho_arquivo, "rb") as f:
            raw_bytes = f.read()

        # No BIFF8 (.xls binário), strings podem estar em Latin-1/ASCII (1 byte/char) ou UTF-16LE (2 bytes/char)
        cpfs_encontrados = set()
        for m in re.findall(rb"\d{3}\.\d{3}\.\d{3}-\d{2}", raw_bytes):
            cpfs_encontrados.add(m.decode("ascii"))
        for m in re.findall(rb"(?:\d\x00){3}\.\x00(?:\d\x00){3}\.\x00(?:\d\x00){3}-\x00(?:\d\x00){2}", raw_bytes):
            cpfs_encontrados.add(m.decode("utf-16le"))

        if cpfs_encontrados:
            bloqueados_por_cpf = {}
            for cpf_fmt in cpfs_encontrados:
                cpf_digits = _normalizar_cpf_digitos(cpf_fmt)
                if len(cpf_digits) == 11:
                    bloqueados_por_cpf[cpf_digits] = {
                        "cpf": cpf_fmt,
                        "cpf_digits": cpf_digits,
                        "nome": "",
                        "situacao_pagamento": "Bloqueado",
                        "motivo_bloqueio": "",
                        "historico": "",
                    }
            if bloqueados_por_cpf:
                logging.info(f"RelPlanilhaPagamento.xls lido via extração direta BIFF8/bytes: {len(bloqueados_por_cpf)} CPFs encontrados.")
                return bloqueados_por_cpf
    except Exception as e:
        logging.error(f"Erro no fallback binário de RelPlanilhaPagamento.xls: {e}")

    logging.warning("Nenhum CPF bloqueado pôde ser extraído de RelPlanilhaPagamento.xls.")
    return {}


def baixar_planilha_situacao_pagamento_rhnet(mes, ano, driver=None) -> dict:
    """
    Acessa o RHNet -> Relatórios -> Fechamento de Folha -> Situação de Pagamento -> Por Órgão,
    emite a planilha de bloqueados para (mes, ano) na pasta Downloads do usuário
    e retorna os CPFs bloqueados lidos de RelPlanilhaPagamento.xls.
    """
    driver_proprio = False
    pasta_downloads = _obter_pasta_downloads()
    caminho_planilha = os.path.join(pasta_downloads, "RelPlanilhaPagamento.xls")

    try:
        # Remove arquivo anterior se existir para garantir que leremos o download novo
        if os.path.exists(caminho_planilha):
            try:
                os.remove(caminho_planilha)
            except OSError as e:
                logging.warning(f"Não foi possível remover planilha antiga em {caminho_planilha}: {e}")

        if driver is None:
            driver = iniciar_chrome(download_path=pasta_downloads)
            driver_proprio = True
            driver.maximize_window()

            if not realizar_login(driver):
                if not realizar_login_portal_antigo(driver):
                    logging.error("Login to RHnet failed.")
                    return {"success": False, "message": "Falha no login do RHNet (Expresso)."}

            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '//*[text()="RHNet"]'))
            )
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            time.sleep(1)

        # 1. No frame "menu", clica em "Relatórios"
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "menu"))
        el_relatorios = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, "//div[.='Relatórios'] | //*[text()='Relatórios']"))
        )
        driver.execute_script("arguments[0].click();", el_relatorios)

        # 2. No frame "principal", navega em Fechamento de Folha -> Situação de Pagamento -> Por Órgão
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        for menu_texto in ("Fechamento de Folha", "Situação de Pagamento", "Por Órgão"):
            el_item = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, f"//div[.='{menu_texto}'] | //*[text()='{menu_texto}']"))
            )
            driver.execute_script("arguments[0].click();", el_item)
            time.sleep(0.3)

        # Preencher Órgão SEDUC
        campo_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "orrhCodg"))
        )
        campo_mes.clear()
        campo_mes.send_keys("309")

        # 3. Preenche Mês e Ano da referência filtrada na página
        mes_str = str(int(mes)).zfill(2)
        ano_str = str(int(ano))

        campo_mes = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "mesReferencia"))
        )
        campo_mes.clear()
        campo_mes.send_keys(mes_str)

        campo_ano = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "anoReferencia"))
        )
        campo_ano.clear()
        campo_ano.send_keys(ano_str)

        # 4. Marca Todos, Bloqueados e Planilha

        # 4. Marca Todos, Bloqueado e Planilha Eletrônica
        el_todos = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[name="tipoPagto"][value="T"]'))
        )
        driver.execute_script("arguments[0].click();", el_todos)

        el_bloqueados = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[name="sitPagto"][value="B"]'))
        )
        driver.execute_script("arguments[0].click();", el_bloqueados)

        el_planilha = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[name="radioTipoArquivo"][value="XLS"]'))
        )
        driver.execute_script("arguments[0].click();", el_planilha)

        # el_todos = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, "/html/body/form/center/table/tbody/tr[3]/td[2]/input[5]"))
        # )
        # driver.execute_script("arguments[0].click();", el_todos)

        # el_bloqueados = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, "/html/body/form/center/table/tbody/tr[4]/td[2]/input[1]"))
        # )
        # driver.execute_script("arguments[0].click();", el_bloqueados)

        # el_planilha = WebDriverWait(driver, 30).until(
        #     EC.presence_of_element_located((By.XPATH, "/html/body/form/center/table/tbody/tr[5]/td[2]/input[2]"))
        # )
        # driver.execute_script("arguments[0].click();", el_planilha)

        # 5. Clica em Emitir
        btn_emitir = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "emitir"))
        )
        driver.execute_script("arguments[0].click();", btn_emitir)

        # 6. Aguarda o download de RelPlanilhaPagamento.xls e lê os CPFs bloqueados
        _aguardar_download_relatorio(caminho_planilha, timeout=120)
        bloqueados_por_cpf = _ler_cpfs_bloqueados_planilha(caminho_planilha)

        return {
            "success": True,
            "caminho_planilha": caminho_planilha,
            "bloqueados_por_cpf": bloqueados_por_cpf,
            "message": f"Planilha emitida com sucesso ({len(bloqueados_por_cpf)} servidor(es) bloqueado(s) no órgão).",
        }

    except Exception as e:
        logging.error(f"Erro ao verificar bloqueio no RHNet: {e}")
        return {"success": False, "message": str(e)}
    finally:
        # Remove o arquivo RelPlanilhaPagamento.xls após a leitura
        if os.path.exists(caminho_planilha):
            try:
                os.remove(caminho_planilha)
                logging.info(f"Arquivo temporário removido: {caminho_planilha}")
            except OSError as e:
                logging.warning(f"Não foi possível remover {caminho_planilha}: {e}")
        if driver and driver_proprio:
            driver.quit()


def bot_verificar_bloqueio_rhnet(processo, cpf, vinculo, superintendente_id, mes, ano, driver=None) -> dict:
    """
    Executa a verificação de bloqueio para um processo individual:
    baixa RelPlanilhaPagamento.xls da referência (mes/ano) e verifica se o CPF do processo consta como Bloqueado.
    """
    resultado_planilha = baixar_planilha_situacao_pagamento_rhnet(mes=mes, ano=ano, driver=driver)
    if not resultado_planilha.get("success"):
        return resultado_planilha

    bloqueados_por_cpf = resultado_planilha.get("bloqueados_por_cpf") or {}
    cpf_digits = _normalizar_cpf_digitos(cpf)
    dados_bloqueio = bloqueados_por_cpf.get(cpf_digits)
    esta_bloqueado = dados_bloqueio is not None

    return {
        "success": True,
        "processo": processo,
        "superintendente_id": superintendente_id,
        "vinculo": vinculo,
        "cpf": cpf,
        "bloqueado": esta_bloqueado,
        "situacao_pagamento": "Bloqueado" if esta_bloqueado else None,
        "dados_bloqueio": dados_bloqueio,
        "message": (
            f"Servidor do processo {processo} consta como BLOQUEADO na folha {int(mes):02d}/{ano}."
            if esta_bloqueado
            else f"Servidor do processo {processo} NÃO consta como bloqueado na folha {int(mes):02d}/{ano}."
        ),
    }