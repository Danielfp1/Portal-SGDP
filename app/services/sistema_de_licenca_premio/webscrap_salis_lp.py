# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
import os
import re
import shutil
import tempfile
import time
import unicodedata
from datetime import datetime

import fitz  # PyMuPDF
from pypdf import PdfReader
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.config.requests import requests_session
from app.utils.expresso_utils import realizar_login_portal_antigo, realizar_login_superintendente
from app.utils.selenium_utils import (
    click_on_invisible_element,
    iniciar_chrome,
    switch_to_frame,
)

# =================================================================================================================================================================
# Constantes e Padrões do SALIS
# =================================================================================================================================================================

BASE_DIR_PDF_SALIS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdf_salis"

TIPOS_LICENCA_PERMITIDOS = ("A", "B", "C", "D", "R")

MAPA_TIPOS_SALIS = {
    "A": {
        "tipo_de_ocorrencia": "Licença para Tratamento de Saúde",
        "tipo_de_ocorrencia_prorrogacao": "Prorrogação de Licença para Tratamento de Saúde",
        "tipos_equivalentes": (
            "Licença para Tratamento de Saúde",
            "Prorrogação de Licença para Tratamento de Saúde",
            "TRATAMENTO DE SAÚDE",
            "TRATAMENTO DE SAUDE",
            "PRORROGAÇÃO DE LICENÇA PARA TRATAMENTO DE SAÚDE",
            "PRORROGACAO DE LICENCA PARA TRATAMENTO DE SAUDE",
        ),
        "tipo_afastamento": "LMA",
    },
    "B": {
        "tipo_de_ocorrencia": "Licença por Motivo de Doença em Pessoa da Família com Remuneração",
        "tipo_de_ocorrencia_prorrogacao": "Prorrogação de Licença por Motivo de Doença em Pessoa da Família com Remuneração",
        "tipos_equivalentes": (
            "Licença por Motivo de Doença em Pessoa da Família com Remuneração",
            "Prorrogação de Licença por Motivo de Doença em Pessoa da Família com Remuneração",
            "DOENÇA EM PESSOA DA FAMÍLIA",
            "DOENCA EM PESSOA DA FAMILIA",
            "PRORROGAÇÃO DE LICENÇA POR MOTIVO DE DOENÇA EM PESSOA DA FAMÍLIA COM REMUNERAÇÃO",
            "PRORROGACAO DE LICENCA POR MOTIVO DE DOENCA EM PESSOA DA FAMILIA COM REMUNERACAO",
        ),
        "tipo_afastamento": "LMB",
    },
    "C": {
        "tipo_de_ocorrencia": "Maternidade",
        "tipo_de_ocorrencia_prorrogacao": "Maternidade",
        "tipos_equivalentes": (
            "Maternidade",
            "MATERNIDADE",
            "Licença Maternidade",
            "LICENÇA MATERNIDADE",
            "LICENCA MATERNIDADE",
        ),
        "tipo_afastamento": "LMC",
    },
    "D": {
        "tipo_de_ocorrencia": "Acidente de Trabalho",
        "tipo_de_ocorrencia_prorrogacao": "Acidente de Trabalho",
        "tipos_equivalentes": (
            "Acidente de Trabalho",
            "ACIDENTE DE TRABALHO",
            "Licença por Acidente de Trabalho",
            "LICENÇA POR ACIDENTE DE TRABALHO",
            "LICENCA POR ACIDENTE DE TRABALHO",
        ),
        "tipo_afastamento": "LMD",
    },
    "R": {
        "tipo_de_ocorrencia": "Readaptação",
        "tipo_de_ocorrencia_prorrogacao": "Readaptação",
        "tipos_equivalentes": (
            "Readaptação",
            "READAPTAÇÃO",
            "READAPTACAO",
            "Readaptação de Função",
            "READAPTAÇÃO DE FUNÇÃO",
            "READAPTACAO DE FUNCAO",
        ),
        "tipo_afastamento": "READAPT",
    },
}

PADRAO_LINHA_LICENCA = re.compile(
    r"(?P<data_digitacao>\d{2}/\d{2}/\d{4})\s+"
    r"(?:(?P<num_licenca>\d+)\s+)?"
    r"(?P<licenca>[A-Z])\s+"
    r"(?P<dias>\d+)\s+"
    r"(?P<data_inicio>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<data_fim>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<status>.+?)"
    r"(?=\s+[SN](?:\s|$)|\s+\d{2}/\d{2}/\d{4}|\s+Total\b|$)"
    r"(?:\s+(?P<retificada>[SN])(?=\s|$))?",
    re.IGNORECASE,
)

STATUS_INVALIDOS_SALIS = (
    "indeferid",
    "cancelad",
    "excluid",
)

STATUS_VALIDOS_SALIS = (
    "deferid",
    "prorrog",
)


# =================================================================================================================================================================
# Funções Auxiliares
# =================================================================================================================================================================

def normalizar_cpf_apenas_numeros(cpf: str) -> str:
    """Remove pontuação do CPF, mantendo apenas os 11 dígitos."""
    return re.sub(r"\D", "", str(cpf or ""))


def formatar_cpf_mascara(cpf_digits: str) -> str:
    """Formata 11 dígitos de CPF em XXX.XXX.XXX-XX."""
    digits = normalizar_cpf_apenas_numeros(cpf_digits)
    if len(digits) == 11:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    return str(cpf_digits or "").strip()


def resumir_erro_curto(erro: Exception | str) -> str:
    """Resume uma exceção ou mensagem de erro em 1 ou 2 palavras."""
    msg = str(erro or "").lower()
    if "timeout" in msg or "timed out" in msg:
        return "erro timeout"
    if "download" in msg or "pdf" in msg:
        return "erro pdf"
    if "sql" in msg or "database" in msg or "banco" in msg or "integrity" in msg:
        return "erro banco"
    if "vinculo" in msg or "vínculo" in msg:
        return "sem vinculo"
    if "login" in msg or "auth" in msg:
        return "erro login"
    if "stale" in msg or "element" in msg or "frame" in msg or "window" in msg:
        return "erro pagina"

    palavras = re.findall(r"[a-zA-ZÀ-ÿ]+", str(erro or ""))
    if not palavras:
        return "erro execução"
    return " ".join(palavras[:2]).lower()


def navigate_to_relatorio_individual(driver) -> bool:
    """Navega para a página 'Relatório Individual' no SALIS."""
    try:
        time.sleep(2)
        if len(driver.window_handles) > 1:
            driver.switch_to.window(driver.window_handles[-1])

        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        click_on_invisible_element(
            driver,
            (By.XPATH, '//div[normalize-space(text())="Relatório Individual"]'),
        )

        time.sleep(2)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True


def _aguardar_download_pdf(
    download_folder: str,
    cpf_digits: str,
    arquivos_antes: set[str],
    timeout: int = 45,
) -> str | None:
    """
    Aguarda o término do download do arquivo PDF na pasta de download configurada.
    """
    inicio = time.time()
    while time.time() - inicio < timeout:
        try:
            atuais = os.listdir(download_folder)
        except OSError:
            time.sleep(0.5)
            continue

        em_andamento = [f for f in atuais if f.endswith(".crdownload") or f.endswith(".tmp")]
        candidatos_pdf = [
            f for f in atuais
            if f.lower().endswith(".pdf") and not f.endswith(".crdownload")
        ]

        novos = [f for f in candidatos_pdf if f not in arquivos_antes]
        por_cpf = [f for f in candidatos_pdf if cpf_digits in f]

        escolhido = None
        if novos:
            escolhido = max(novos, key=lambda f: os.path.getmtime(os.path.join(download_folder, f)))
        elif por_cpf and not em_andamento:
            escolhido = max(por_cpf, key=lambda f: os.path.getmtime(os.path.join(download_folder, f)))

        if escolhido and not em_andamento:
            caminho = os.path.join(download_folder, escolhido)
            if os.path.exists(caminho) and os.path.getsize(caminho) > 0:
                return caminho

        time.sleep(0.5)

    return None


def _limpar_pesquisa_salis(driver) -> None:
    """Clica no botão Limpar do SALIS e limpa o campo de CPF."""
    try:
        botoes_limpar = driver.find_elements(
            By.XPATH,
            "//input[contains(translate(@value, 'limpar', 'LIMPAR'), 'LIMPAR')] | "
            "//button[contains(translate(normalize-space(.), 'limpar', 'LIMPAR'), 'LIMPAR')] | "
            "//*[@id='formulario:botaoLimpar']",
        )
        for btn in botoes_limpar:
            if btn.is_displayed() and btn.is_enabled():
                btn.click()
                break
    except Exception:
        pass

    try:
        campo_cpf = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "formulario:_idJsp10"))
        )
        try:
            campo_cpf.click()
        except Exception:
            pass
        try:
            campo_cpf.clear()
        except Exception:
            pass
    except Exception:
        pass


def procurar_cpf(
    driver,
    cpf: str,
    download_folder: str = None,
    retornar_motivo: bool = False,
):
    """
    Preenche o CPF no formulário do SALIS, pesquisa, expede o PDF e move para:
    Z:\\SUPGDP\\SISTEMA_SGDP\\PORTAL SGDP\\RECURSOS\\documentos\\Sistema de Licença-Prêmio\\pdf_salis\\<numero_cpf>
    """
    cpf_digits = normalizar_cpf_apenas_numeros(cpf)
    if not cpf_digits:
        logging.error(f"CPF inválido: {cpf}")
        return (None, "cpf inválido") if retornar_motivo else None

    if not download_folder:
        download_folder = os.path.join(os.path.expanduser("~"), "Downloads")

    arquivos_antes = set(os.listdir(download_folder)) if os.path.exists(download_folder) else set()

    try:
        preencher_cpf_el = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.ID, "formulario:_idJsp10"))
        )
        preencher_cpf_el.clear()
        preencher_cpf_el.send_keys(cpf_digits)

        botao_procurar = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.ID, "formulario:botaoProcurarCPF"))
        )
        botao_procurar.click()

        try:
            WebDriverWait(driver, 1, poll_frequency=0.1).until(
                lambda d: "Número de prontuário ou CPF não encontrado!" in d.page_source
            )
            logging.warning(
                f"CPF {cpf_digits}: 'Número de prontuário ou CPF não encontrado!'."
            )
            _limpar_pesquisa_salis(driver)
            return (None, "não encontrado") if retornar_motivo else None
        except Exception:
            pass

        expedir_pdf = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.ID, "formulario:_idJsp21"))
        )
        expedir_pdf.click()

        caminho_baixado = _aguardar_download_pdf(
            download_folder=download_folder,
            cpf_digits=cpf_digits,
            arquivos_antes=arquivos_antes,
            timeout=45,
        )

        _limpar_pesquisa_salis(driver)

        if not caminho_baixado:
            logging.error(f"Timeout aguardando download do PDF para o CPF {cpf_digits}.")
            return (None, "erro download") if retornar_motivo else None

        pasta_cpf = os.path.join(BASE_DIR_PDF_SALIS, cpf_digits)
        os.makedirs(pasta_cpf, exist_ok=True)

        nome_arquivo = f"relatorio_individual_{cpf_digits}.pdf"
        caminho_destino = os.path.join(pasta_cpf, nome_arquivo)

        if os.path.exists(caminho_destino):
            try:
                os.remove(caminho_destino)
            except OSError:
                pass

        shutil.move(caminho_baixado, caminho_destino)
        logging.info(f"PDF salvo em: {caminho_destino}")
        return (caminho_destino, None) if retornar_motivo else caminho_destino

    except Exception as e:
        logging.error(f"Erro em procurar_cpf ({cpf_digits}): {e}")
        _limpar_pesquisa_salis(driver)
        motivo = resumir_erro_curto(e)
        return (None, motivo) if retornar_motivo else None


def _normalizar_status_salis(status: str) -> str:
    """Remove acentos, normaliza espaços e converte para minúsculas."""
    texto = unicodedata.normalize("NFKD", str(status or ""))
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", texto).strip().lower()


def _eh_status_prorrogacao(status: str) -> bool:
    """Retorna True se o status indicar Prorrogação (tolerando quebras/acentos)."""
    status_compacto = _normalizar_status_salis(status).replace(" ", "")
    return "prorrog" in status_compacto


def _status_licenca_valido(status: str) -> bool:
    """
    Retorna True somente se o status da licença no PDF do SALIS for
    Deferida/Deferido ou Prorrogação/Prorrogada, rejeitando explicitamente
    Indeferida, Cancelada ou Excluída.
    """
    status_norm = _normalizar_status_salis(status)
    if not status_norm:
        return False

    status_compacto = status_norm.replace(" ", "")
    if any(inv in status_compacto for inv in STATUS_INVALIDOS_SALIS):
        return False

    return any(val in status_compacto for val in STATUS_VALIDOS_SALIS)


def _status_licenca_invalido(status: str) -> bool:
    """Compatibilidade: retorna True se o status não for Deferida nem Prorrogação."""
    return not _status_licenca_valido(status)


def extrair_conteudo_pdf(caminho_pdf: str) -> list[dict]:
    """
    Lê o conteúdo de TODAS as páginas do PDF baixado do SALIS e extrai as ocorrências
    dos tipos 'A', 'B', 'C', 'D' e 'R' com Status 'Deferida' ou 'Prorrogação'.
    As datas são serializadas em formato ISO (YYYY-MM-DD) para envio via JSON à API.
    """
    if not caminho_pdf or not os.path.exists(caminho_pdf):
        logging.error(f"Arquivo PDF não encontrado: {caminho_pdf}")
        return []

    texto_paginas = []
    try:
        with fitz.open(caminho_pdf) as doc:
            for pagina in doc:
                texto_paginas.append(pagina.get_text("text") or "")
    except Exception as e_fitz:
        logging.warning(f"Falha ao ler PDF com PyMuPDF ({e_fitz}), tentando pypdf...")
        try:
            reader = PdfReader(caminho_pdf)
            for pagina in reader.pages:
                texto_paginas.append(pagina.extract_text() or "")
        except Exception as e_pypdf:
            logging.error(f"Falha ao extrair texto do PDF {caminho_pdf}: {e_pypdf}")
            return []

    ocorrencias = []
    chaves_vistas = set()

    for texto_pagina in texto_paginas:
        vinculo_pagina = None
        match_vinculo = re.search(r"V[ÍI]NCULO\s*:\s*(\d+)", texto_pagina, re.IGNORECASE)
        if match_vinculo:
            vinculo_pagina = int(match_vinculo.group(1))

        matricula_pagina = None
        match_matricula = re.search(r"MATR[ÍI]CULA\s*:\s*(\d+)", texto_pagina, re.IGNORECASE)
        if match_matricula:
            matricula_pagina = match_matricula.group(1)

        texto_normalizado = re.sub(r"\s+", " ", texto_pagina)

        for match in PADRAO_LINHA_LICENCA.finditer(texto_normalizado):
            tipo_licenca = (match.group("licenca") or "").strip().upper()
            if tipo_licenca not in TIPOS_LICENCA_PERMITIDOS:
                continue

            status = (match.group("status") or "").strip()
            if not _status_licenca_valido(status):
                continue

            try:
                dt_inicio = datetime.strptime(match.group("data_inicio"), "%d/%m/%Y").date()
                dt_fim = datetime.strptime(match.group("data_fim"), "%d/%m/%Y").date()
                dt_digitacao = datetime.strptime(match.group("data_digitacao"), "%d/%m/%Y").date()
            except ValueError:
                continue

            num_licenca = (match.group("num_licenca") or "").strip()
            dias = int(match.group("dias"))
            retificada = (match.group("retificada") or "").strip().upper()

            chave = (tipo_licenca, dt_inicio.isoformat(), dt_fim.isoformat(), num_licenca)
            if chave in chaves_vistas:
                continue
            chaves_vistas.add(chave)

            info_tipo = MAPA_TIPOS_SALIS[tipo_licenca]
            eh_prorrogacao = _eh_status_prorrogacao(status)
            tipo_ocorrencia = (
                info_tipo["tipo_de_ocorrencia_prorrogacao"]
                if eh_prorrogacao
                else info_tipo["tipo_de_ocorrencia"]
            )

            ocorrencias.append(
                {
                    "licenca": tipo_licenca,
                    "tipo_de_ocorrencia": tipo_ocorrencia,
                    "tipo_afastamento": info_tipo["tipo_afastamento"],
                    "tipos_equivalentes": list(info_tipo["tipos_equivalentes"]),
                    "data_de_inicio": dt_inicio.isoformat(),
                    "data_de_termino": dt_fim.isoformat(),
                    "data_digitacao": dt_digitacao.strftime("%d/%m/%Y"),
                    "num_licenca": num_licenca,
                    "dias": dias,
                    "status": status,
                    "retificada": retificada,
                    "vinculo_pdf": vinculo_pagina,
                    "matricula_pdf": matricula_pagina,
                    "caminho_pdf": caminho_pdf,
                }
            )

    return ocorrencias


def popular_ocorrencia_salis_api(
    cpf: str,
    ocorrencias: list[dict],
    caminho_pdf: str,
    usuario_id: int = 15,
    vinculo_id: int | None = None,
) -> dict:
    """
    Envia as ocorrências extraídas do PDF do SALIS para a rota da API
    `/api/sistema_de_licenca_premio/popular_ocorrencia_salis`, que realiza
    as consultas e inserções no banco de dados.
    """
    cpf_digits = normalizar_cpf_apenas_numeros(cpf)
    payload = {
        "cpf": cpf_digits,
        "cpf_formatado": formatar_cpf_mascara(cpf_digits),
        "vinculo_id": int(vinculo_id) if vinculo_id else None,
        "caminho_pdf": caminho_pdf,
        "usuario_id": int(usuario_id) if usuario_id else 15,
        "ocorrencias": ocorrencias,
    }

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/popular_ocorrencia_salis",
        json=payload,
    )

    try:
        api_data = response.json()
    except Exception:
        raise RuntimeError(f"Erro na resposta da API ({response.status_code}).")

    if response.status_code >= 400:
        msg_erro = (
            api_data.get("message")
            if isinstance(api_data, dict)
            else f"Erro na API ({response.status_code})."
        )
        raise RuntimeError(msg_erro or f"Erro na API ({response.status_code}).")

    if isinstance(api_data, int):
        return {"status": "success", "inseridos": api_data}

    if isinstance(api_data, dict):
        if api_data.get("status") == "error":
            raise RuntimeError(api_data.get("message") or "Erro ao popular ocorrências na API.")
        return api_data

    return {"status": "success", "inseridos": 0}


# =================================================================================================================================================================
# Serviço Principal de Execução Individual no Modal GEVAN
# =================================================================================================================================================================

def executar_webscrap_salis_individual_service(
    cpf: str,
    vinculo_id: int | None = None,
    usuario_id: int = 15,
) -> dict:
    """
    Executa o webscraping do SALIS individualmente para o CPF e vínculo selecionados
    no modal de Cadastro Manual de Ocorrências (GEVAN) e envia os dados extraídos
    para a rota `/api/sistema_de_licenca_premio/popular_ocorrencia_salis` da API.
    """
    cpf_digits = normalizar_cpf_apenas_numeros(cpf)
    if not cpf_digits or len(cpf_digits) != 11:
        return {
            "status": "error",
            "message": f"CPF inválido para consulta no SALIS: {cpf}",
        }

    download_folder = tempfile.mkdtemp(prefix=f"salis_ind_{cpf_digits}_")
    driver = None

    try:
        driver = iniciar_chrome(download_path=download_folder)
        driver.maximize_window()
        try:
            driver.execute_cdp_cmd(
                "Page.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": download_folder},
            )
        except Exception:
            pass

        # if not realizar_login_portal_antigo(driver):
        if not realizar_login_superintendente(driver):
            return {
                "status": "error",
                "message": "Falha ao realizar login no Expresso.",
            }

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Sistema de Acompanhamento a Licença do Servidor"]'))

        if not navigate_to_relatorio_individual(driver):
            return {
                "status": "error",
                "message": "Falha ao navegar para 'Relatório Individual' no SALIS.",
            }

        caminho_pdf, motivo_falha = procurar_cpf(
            driver=driver,
            cpf=cpf_digits,
            download_folder=download_folder,
            retornar_motivo=True,
        )

        if not caminho_pdf:
            if motivo_falha == "não encontrado":
                return {
                    "status": "warning",
                    "message": "Número de prontuário ou CPF não encontrado no SALIS.",
                    "extraidas": 0,
                    "inseridos": 0,
                }
            return {
                "status": "error",
                "message": f"Não foi possível baixar o relatório do SALIS ({motivo_falha or 'erro download'}).",
            }

        ocorrencias = extrair_conteudo_pdf(caminho_pdf)

        if not ocorrencias:
            return {
                "status": "success",
                "message": "Consulta SALIS concluída: nenhuma licença dos tipos A, B, C, D ou R com status Deferida ou Prorrogação foi encontrada no PDF.",
                "extraidas": 0,
                "inseridos": 0,
            }

        resposta_api = popular_ocorrencia_salis_api(
            cpf=cpf_digits,
            ocorrencias=ocorrencias,
            caminho_pdf=caminho_pdf,
            usuario_id=usuario_id or 15,
            vinculo_id=int(vinculo_id) if vinculo_id else None,
        )

        inseridos = int(
            resposta_api.get("inseridos")
            or resposta_api.get("total_inseridos")
            or 0
        )

        if resposta_api.get("message"):
            msg = resposta_api["message"]
        elif inseridos > 0:
            msg = (
                f"Consulta SALIS concluída com sucesso! "
                f"{len(ocorrencias)} licença(s) A/B/C/D/R (Deferida/Prorrogação) encontrada(s) no PDF e "
                f"{inseridos} nova(s) ocorrência(s) inserida(s) para este vínculo."
            )
        else:
            msg = (
                f"Consulta SALIS concluída: {len(ocorrencias)} licença(s) A/B/C/D/R (Deferida/Prorrogação) encontrada(s) no PDF, "
                f"mas nenhuma nova ocorrência precisou ser inserida (já cadastradas ou anteriores à data de início do vínculo)."
            )

        return {
            "status": resposta_api.get("status", "success"),
            "message": msg,
            "extraidas": len(ocorrencias),
            "inseridos": inseridos,
        }

    except Exception as e:
        logging.error(f"Erro no webscraping individual do SALIS (CPF {cpf_digits}, vinculo_id={vinculo_id}): {e}")
        return {
            "status": "error",
            "message": f"Erro ao executar o robô SALIS: {str(e)}",
        }
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass
        if os.path.exists(download_folder):
            shutil.rmtree(download_folder, ignore_errors=True)
