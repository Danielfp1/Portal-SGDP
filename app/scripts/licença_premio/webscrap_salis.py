import os
import re
import sys
import time
import shutil
import logging
import tempfile
from datetime import datetime, date

import fitz  # PyMuPDF
import pandas as pd
from pypdf import PdfReader
from sqlalchemy import select, or_

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.db import db
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.utils.selenium_utils import (
    click_on_invisible_element,
    switch_to_frame,
    iniciar_chrome,
)

from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

BASE_DIR_PDF_SALIS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdf_salis"
CAMINHO_EXCEL_SALIS = r"C:\Users\70462036103\Documents\bot_salis.xlsx"

MAPA_TIPOS_SALIS = {
    "A": {
        "tipo_de_ocorrencia": "Licença para Tratamento de Saúde",
        "tipos_equivalentes": (
            "Licença para Tratamento de Saúde",
            "TRATAMENTO DE SAÚDE",
            "TRATAMENTO DE SAUDE",
        ),
        "tipo_afastamento": "LMA",
    },
    "B": {
        "tipo_de_ocorrencia": "Licença por Motivo de Doença em Pessoa da Família com Remuneração",
        "tipos_equivalentes": (
            "Licença por Motivo de Doença em Pessoa da Família com Remuneração",
            "DOENÇA EM PESSOA DA FAMÍLIA",
            "DOENCA EM PESSOA DA FAMILIA",
        ),
        "tipo_afastamento": "LMB",
    },
    "C": {
        "tipo_de_ocorrencia": "Maternidade",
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
        "tipos_equivalentes": (
            "Acidente de Trabalho",
            "ACIDENTE DE TRABALHO",
            "Licença por Acidente de Trabalho",
            "LICENÇA POR ACIDENTE DE TRABALHO",
            "LICENCA POR ACIDENTE DE TRABALHO",
        ),
        "tipo_afastamento": "LMD",
    },
}

PADRAO_LINHA_LICENCA = re.compile(
    r"(?P<data_digitacao>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<num_licenca>\d+)\s+"
    r"(?P<licenca>[A-Z])\s+"
    r"(?P<dias>\d+)\s+"
    r"(?P<data_inicio>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<data_fim>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<status>\S+)"
    r"(?:\s+(?P<retificada>[A-Z]))?",
    re.IGNORECASE,
)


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


def carregar_ou_criar_planilha_salis(caminho_excel: str = CAMINHO_EXCEL_SALIS) -> tuple[pd.DataFrame, str, str]:
    """
    Lê a planilha bot_salis.xlsx contendo as colunas CPF e Status.
    Caso o arquivo ainda não exista (ou esteja vazio), popula com os CPFs
    retornados por buscar_cpfs_ranking_lp() e salva.
    Retorna (df, nome_coluna_cpf, nome_coluna_status).
    """
    if os.path.exists(caminho_excel):
        df = pd.read_excel(caminho_excel, dtype=str, engine="openpyxl")
    else:
        cpfs_ranking = buscar_cpfs_ranking_lp()
        df = pd.DataFrame({"CPF": cpfs_ranking, "Status": [""] * len(cpfs_ranking)})
        os.makedirs(os.path.dirname(caminho_excel), exist_ok=True)
        df.to_excel(caminho_excel, index=False, engine="openpyxl")

    # Identifica as colunas CPF e Status (case-insensitive)
    col_cpf = None
    col_status = None
    for col in df.columns:
        nome_limpo = str(col).strip().lower()
        if nome_limpo == "cpf" and col_cpf is None:
            col_cpf = col
        elif nome_limpo == "status" and col_status is None:
            col_status = col

    if col_cpf is None:
        col_cpf = "CPF"
        if col_cpf not in df.columns:
            df[col_cpf] = ""

    if col_status is None:
        col_status = "Status"
        if col_status not in df.columns:
            df[col_status] = ""

    # Se a planilha existir porém não tiver nenhum CPF preenchido, preenche com buscar_cpfs_ranking_lp()
    if df.empty or df[col_cpf].dropna().astype(str).str.strip().replace("", pd.NA).dropna().empty:
        cpfs_ranking = buscar_cpfs_ranking_lp()
        df = pd.DataFrame({col_cpf: cpfs_ranking, col_status: [""] * len(cpfs_ranking)})
        salvar_planilha_salis(df, caminho_excel)

    return df, col_cpf, col_status


def salvar_planilha_salis(df: pd.DataFrame, caminho_excel: str = CAMINHO_EXCEL_SALIS) -> None:
    """Salva o DataFrame atualizado de volta no arquivo bot_salis.xlsx."""
    try:
        df.to_excel(caminho_excel, index=False, engine="openpyxl")
    except PermissionError:
        logging.warning(
            f"Permissão negada ao salvar '{caminho_excel}' (verifique se o arquivo está aberto no Excel)."
        )
    except Exception as e:
        logging.error(f"Erro ao salvar planilha '{caminho_excel}': {e}")


def _status_ja_preenchido(valor_status) -> bool:
    """Retorna True se a célula de Status já possui valor preenchido."""
    if valor_status is None or pd.isna(valor_status):
        return False
    texto = str(valor_status).strip()
    if not texto or texto.lower() in ("nan", "none", "null"):
        return False
    return True


def buscar_cpfs_ranking_lp() -> list[str]:
    """
    Busca todos os CPFs dos servidores presentes em RankingLP:
    RankingLP.vinculo_id -> Vinculo.id -> Vinculo.servidor_id -> Servidor.cpf
    """
    stmt = (
        select(Servidor.cpf)
        .select_from(RankingLP)
        .join(Vinculo, RankingLP.vinculo_id == Vinculo.id)
        .join(Servidor, Vinculo.servidor_id == Servidor.id)
        .where(Servidor.cpf.isnot(None))
        .distinct()
    )
    rows = db.session.execute(stmt).scalars().all()

    cpfs_unicos = []
    vistos = set()
    for cpf in rows:
        cpf_limpo = (cpf or "").strip()
        digits = normalizar_cpf_apenas_numeros(cpf_limpo)
        if not digits or digits in vistos:
            continue
        vistos.add(digits)
        cpfs_unicos.append(cpf_limpo)

    return cpfs_unicos


def buscar_vinculos_ativos_por_cpf(cpf: str) -> list[Vinculo]:
    """
    Retorna os vínculos ativos (data_fim IS NULL ou data_fim > hoje) do servidor
    correspondente ao CPF informado.
    """
    cpf_digits = normalizar_cpf_apenas_numeros(cpf)
    cpf_mascara = formatar_cpf_mascara(cpf_digits)
    hoje = date.today()

    vinculos = (
        db.session.query(Vinculo)
        .join(Servidor, Vinculo.servidor_id == Servidor.id)
        .filter(
            or_(
                Servidor.cpf == cpf_mascara,
                Servidor.cpf == cpf_digits,
            ),
            or_(
                Vinculo.data_fim.is_(None),
                Vinculo.data_fim > hoje,
            ),
        )
        .order_by(Vinculo.data_inicio.asc(), Vinculo.id.asc())
        .all()
    )

    if not vinculos:
        # Fallback: caso o vínculo do RankingLP esteja sem filtro de data_fim
        vinculos = (
            db.session.query(Vinculo)
            .join(Servidor, Vinculo.servidor_id == Servidor.id)
            .join(RankingLP, RankingLP.vinculo_id == Vinculo.id)
            .filter(
                or_(
                    Servidor.cpf == cpf_mascara,
                    Servidor.cpf == cpf_digits,
                )
            )
            .order_by(Vinculo.data_inicio.asc(), Vinculo.id.asc())
            .all()
        )

    return vinculos


def automate_RHnet(cpf_number=None, driver=None, periodo=None, download_folder=None):
    """
    Automatiza o acesso ao SALIS via Expresso, baixa o PDF do Relatório Individual
    para cada CPF (da planilha bot_salis.xlsx ou para um CPF específico),
    extrai as licenças A, B, C e D e popula AfastamentosLp.
    """
    criou_driver = False
    if not download_folder:
        download_folder = tempfile.mkdtemp(prefix="salis_download_")

    try:
        if driver is None:
            driver = iniciar_chrome(download_path=download_folder)
            criou_driver = True

        try:
            driver.execute_cdp_cmd(
                "Page.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": download_folder},
            )
        except Exception:
            pass

        if not realizar_login_portal_antigo(driver):
            logging.error("Login to SALIS (Expresso) failed.")
            return {"success": False, "message": "Falha no login do Expresso/SALIS."}

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="SALIS"]'))

        if not navigate_to_relatorio_individual(driver):
            logging.error("Navigation to 'Exportar Relatório Individual' failed.")
            return {"success": False, "message": "Falha na navegação SALIS."}

        if cpf_number:
            cpfs_licenca_premio = [cpf_number]
        else:
            cpfs_licenca_premio = buscar_cpfs_ranking_lp()

        total = len(cpfs_licenca_premio)
        sucessos = 0
        falhas = 0

        for idx, cpf_atual in enumerate(cpfs_licenca_premio, start=1):
            logging.info(f"[{idx}/{total}] Processando CPF: {cpf_atual}")
            try:
                caminho_pdf, motivo_falha = procurar_cpf(
                    driver,
                    cpf_atual,
                    download_folder=download_folder,
                    retornar_motivo=True,
                )
                if not caminho_pdf:
                    logging.error(
                        f"Exportar PDF 'Relatório Individual' não retornou PDF para o CPF {cpf_atual} ({motivo_falha})."
                    )
                    falhas += 1
                    continue

                ocorrencias_extraidas = extrair_conteudo_pdf(caminho_pdf)
                inseridos = popular_conteudo_pdf(
                    cpf=cpf_atual,
                    ocorrencias=ocorrencias_extraidas,
                    caminho_pdf=caminho_pdf,
                )
                logging.info(
                    f"CPF {cpf_atual}: {len(ocorrencias_extraidas)} ocorrência(s) A/B/C/D extraída(s), "
                    f"{inseridos} registro(s) inserido(s) em AfastamentosLp."
                )
                sucessos += 1
            except Exception as err_cpf:
                logging.error(f"Erro ao processar CPF {cpf_atual}: {err_cpf}")
                falhas += 1

            time.sleep(0.3)

        return {
            "success": True,
            "total": total,
            "sucessos": sucessos,
            "falhas": falhas,
        }

    except Exception as e:
        logging.error(f"An unexpected error occurred during SALIS automation: {e}")
        return {"success": False, "message": str(e)}
    finally:
        if criou_driver and driver is not None:
            try:
                driver.quit()
            except Exception:
                pass
        print("End SALIS exec")


def navigate_to_relatorio_individual(driver):
    """Navega para a página 'Relatório Individual' no SALIS."""
    try:
        time.sleep(2)
        if len(driver.window_handles) > 1:
            driver.switch_to.window(driver.window_handles[-1])

        # O submenu 'Relatório Individual' fica no DOM do frame 'principal', e não no 'menu'
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        click_on_invisible_element(
            driver,
            (By.XPATH, '//div[normalize-space(text())="Relatório Individual"]'),
        )

        # Aguarda o recarregamento do frame principal após o clique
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
    timeout: int = 40,
) -> str | None:
    """
    Aguarda o término do download do arquivo PDF (ex: relatório_individual_79487343172.pdf)
    na pasta de download configurada.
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

        # Prioriza arquivo novo ou que contenha o CPF no nome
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
    """
    Clica no botão Limpar do SALIS após executar um CPF e limpa o campo formulario:_idJsp10
    antes de digitar o próximo CPF do lote.
    """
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
    Preenche o CPF no formulário do SALIS, pesquisa, expede o PDF
    (ex: relatório_individual_79487343172.pdf), move para:
    Z:\\SUPGDP\\SISTEMA_SGDP\\PORTAL SGDP\\RECURSOS\\documentos\\Sistema de Licença-Prêmio\\pdf_salis\\<numero_cpf>
    e aciona a limpeza (formulario:_idJsp10) para deixar pronto para o próximo CPF do lote.

    Se retornar_motivo=True, retorna (caminho_destino | None, motivo_str | None).
    Caso contrário, retorna apenas caminho_destino | None.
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

        # Verifica por no máximo 1 segundo se apareceu "Número de prontuário ou CPF não encontrado!"
        try:
            WebDriverWait(driver, 1, poll_frequency=0.1).until(
                lambda d: "Número de prontuário ou CPF não encontrado!" in d.page_source
            )
            logging.warning(
                f"CPF {cpf_digits}: 'Número de prontuário ou CPF não encontrado!' — pulando para o próximo."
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

        # Após baixar o PDF, limpa o campo/formulário (By.ID, "formulario:_idJsp10") para o próximo CPF do lote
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


STATUS_INVALIDOS_SALIS = (
    "indeferida",
    "indeferido",
    "cancelado",
    "cancelada",
    "excluido",
    "excluído",
    "excluida",
    "excluída",
)


def _status_licenca_invalido(status: str) -> bool:
    """
    Retorna True se o status da licença no PDF do SALIS for inválido para cadastro:
    Indeferida/Indeferido, Cancelado/Cancelada, Excluido/Excluído/Excluida/Excluída.
    """
    status_norm = (status or "").strip().lower()
    if not status_norm:
        return True
    return any(status_norm.startswith(inv) or status_norm == inv for inv in STATUS_INVALIDOS_SALIS)


def extrair_conteudo_pdf(caminho_pdf: str) -> list[dict]:
    """
    Lê o conteúdo de TODAS as páginas do PDF baixado do SALIS (tanto as seções
    de MATRÍCULA quanto as de VÍNCULO) e extrai as ocorrências
    dos tipos 'A', 'B', 'C' e 'D' que não estejam Indeferida, Cancelado/a ou Excluído/a.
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
        # Identifica se a página traz MATRÍCULA ou VÍNCULO no cabeçalho
        vinculo_pagina = None
        match_vinculo = re.search(r"V[ÍI]NCULO\s*:\s*(\d+)", texto_pagina, re.IGNORECASE)
        if match_vinculo:
            vinculo_pagina = int(match_vinculo.group(1))

        matricula_pagina = None
        match_matricula = re.search(r"MATR[ÍI]CULA\s*:\s*(\d+)", texto_pagina, re.IGNORECASE)
        if match_matricula:
            matricula_pagina = match_matricula.group(1)

        # Normaliza quebras de linha em espaços para capturar linhas que possam ter quebrado no layout
        texto_normalizado = re.sub(r"\s+", " ", texto_pagina)

        for match in PADRAO_LINHA_LICENCA.finditer(texto_normalizado):
            tipo_licenca = (match.group("licenca") or "").strip().upper()
            if tipo_licenca not in ("A", "B", "C", "D"):
                continue

            status = (match.group("status") or "").strip()
            if _status_licenca_invalido(status):
                continue

            try:
                dt_inicio = datetime.strptime(match.group("data_inicio"), "%d/%m/%Y").date()
                dt_fim = datetime.strptime(match.group("data_fim"), "%d/%m/%Y").date()
                dt_digitacao = datetime.strptime(match.group("data_digitacao"), "%d/%m/%Y").date()
            except ValueError:
                continue

            num_licenca = match.group("num_licenca")
            dias = int(match.group("dias"))
            retificada = (match.group("retificada") or "").strip().upper()

            chave = (tipo_licenca, dt_inicio, dt_fim, num_licenca)
            if chave in chaves_vistas:
                continue
            chaves_vistas.add(chave)

            info_tipo = MAPA_TIPOS_SALIS[tipo_licenca]
            ocorrencias.append(
                {
                    "licenca": tipo_licenca,
                    "tipo_de_ocorrencia": info_tipo["tipo_de_ocorrencia"],
                    "tipo_afastamento": info_tipo["tipo_afastamento"],
                    "data_de_inicio": dt_inicio,
                    "data_de_termino": dt_fim,
                    "data_digitacao": dt_digitacao.strftime("%d/%m/%Y"),
                    "num_licenca": num_licenca,
                    "dias": dias,
                    "status": status,
                    "retificada": retificada,
                    "vinculo_pdf": vinculo_pagina,
                    "matricula_pdf": matricula_pagina,
                }
            )

    return ocorrencias


def _periodo_ocorrencia_valido_para_vinculo(oc: dict, vinculo: Vinculo) -> bool:
    """
    Verifica se a ocorrência deve ser cadastrada para o vínculo.
    Regra:
    - O período da ocorrência deve ser posterior à data_inicio do vínculo.
    - Se a data_inicio do vínculo for maior que a data_de_inicio da ocorrência
      (vinculo.data_inicio > ocorrencia.data_de_inicio), NÃO cadastra para esse vínculo.
    """
    if not vinculo.data_inicio:
        return True

    dt_inicio_oc = oc.get("data_de_inicio")
    if not dt_inicio_oc:
        return False

    if vinculo.data_inicio > dt_inicio_oc:
        return False

    return True


def _ocorrencia_ja_existe(
    vinculo_id: int,
    dt_inicio: date,
    dt_fim: date,
    tipos_equivalentes: tuple[str, ...],
) -> bool:
    """
    Verifica se já existe ocorrência para o mesmo vinculo_id, data_de_inicio,
    data_de_termino e tipo_de_ocorrencia equivalente (em AfastamentosLp ou Ocorrencia):
      - Tipo A: "Licença para Tratamento de Saúde" ou "TRATAMENTO DE SAÚDE"
      - Tipo B: "Licença por Motivo de Doença em Pessoa da Família com Remuneração" ou "DOENÇA EM PESSOA DA FAMÍLIA"
      - Tipo C: "Maternidade" ou "Licença Maternidade"
      - Tipo D: "Acidente de Trabalho" ou "Licença por Acidente de Trabalho"
    """
    existente_afastamento = (
        db.session.query(AfastamentosLp.id)
        .filter(
            AfastamentosLp.vinculo_id == vinculo_id,
            AfastamentosLp.data_de_inicio == dt_inicio,
            AfastamentosLp.data_de_termino == dt_fim,
            AfastamentosLp.tipo_de_ocorrencia.in_(tipos_equivalentes),
        )
        .first()
    )
    if existente_afastamento:
        return True

    existente_ocorrencia = (
        db.session.query(Ocorrencia.id)
        .filter(
            Ocorrencia.vinculo_id == vinculo_id,
            Ocorrencia.data_de_inicio == dt_inicio,
            Ocorrencia.data_de_termino == dt_fim,
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.in_(tipos_equivalentes),
        )
        .first()
    )
    if existente_ocorrencia:
        return True

    return False


def popular_conteudo_pdf(
    cpf: str,
    ocorrencias: list[dict],
    caminho_pdf: str,
    usuario_id: int = 15,
) -> int:
    """
    Popula a tabela AfastamentosLp (SGDP_SISTEMA_LP_AFASTAMENTOS) com as ocorrências
    extraídas do PDF do SALIS (tipos A, B, C e D).

    - usuario_id = 15
    - origem = "SALIS"
    - tipo_de_ocorrencia:
        * A -> "Licença para Tratamento de Saúde"
        * B -> "Licença por Motivo de Doença em Pessoa da Família com Remuneração"
        * C -> "Maternidade"
        * D -> "Acidente de Trabalho"
    - Se o servidor possuir 2 (ou mais) vínculos ativos na tabela Vinculo, cadastra
      a ocorrência para cada vínculo ativo cuja data_inicio NÃO seja maior que a
      data_de_inicio da ocorrência (período da ocorrência >= data_inicio do vínculo).
    """
    if not ocorrencias:
        return 0

    vinculos_ativos = buscar_vinculos_ativos_por_cpf(cpf)
    if not vinculos_ativos:
        logging.warning(f"Nenhum vínculo ativo encontrado para o CPF {cpf}.")
        return 0

    cpf_formatado = formatar_cpf_mascara(cpf)
    novos_registros = []
    chaves_lote = set()

    for oc in ocorrencias:
        tipo_codigo = (oc.get("licenca") or "").upper()
        info_tipo = MAPA_TIPOS_SALIS.get(tipo_codigo)
        if not info_tipo:
            continue

        tipo_ocorrencia = info_tipo["tipo_de_ocorrencia"]
        tipos_equivalentes = info_tipo["tipos_equivalentes"]
        tipo_afastamento = info_tipo["tipo_afastamento"]

        dt_inicio = oc["data_de_inicio"]
        dt_fim = oc["data_de_termino"]

        for vinculo in vinculos_ativos:
            # Verifica a regra de data_inicio do vínculo vs período da ocorrência
            if not _periodo_ocorrencia_valido_para_vinculo(oc, vinculo):
                continue

            chave_insercao = (vinculo.id, dt_inicio, dt_fim, tipo_codigo)
            if chave_insercao in chaves_lote:
                continue

            # Evita duplicar se já existir registro equivalente para o mesmo vinculo_id, início e término
            if _ocorrencia_ja_existe(
                vinculo_id=vinculo.id,
                dt_inicio=dt_inicio,
                dt_fim=dt_fim,
                tipos_equivalentes=tipos_equivalentes,
            ):
                continue

            chaves_lote.add(chave_insercao)

            novo_afastamento = AfastamentosLp(
                vinculo_id=vinculo.id,
                cpf=cpf_formatado,
                data_de_inicio=dt_inicio,
                data_de_termino=dt_fim,
                tipo_de_ocorrencia=tipo_ocorrencia,
                sujeito_confirmacao=True,
                origem="SALIS",
                tipo_afastamento=tipo_afastamento,
                caminho_pdf=caminho_pdf,
            )
            novos_registros.append(novo_afastamento)

    if not novos_registros:
        return 0

    try:
        db.session.add_all(novos_registros)
        db.session.commit()
        return len(novos_registros)
    except Exception as e:
        db.session.rollback()
        logging.error(f"Erro ao salvar AfastamentosLp para o CPF {cpf}: {e}")
        raise


def processar_webscrap_lote():
    """
    Cria o contexto da aplicação Flask, lê a planilha C:\\Users\\70462036103\\Documents\\bot_salis.xlsx
    (colunas CPF e Status), pula os CPFs que já possuem Status preenchido,
    executa o webscraping no SALIS em lote, insere as ocorrências A, B, C e D,
    e atualiza o Status na planilha:
      - "sucesso": quando houve inserção/processamento com sucesso
      - "não encontrado": quando não houve alterações ou o CPF não foi encontrado no SALIS
      - erro em 1 ou 2 palavras: quando ocorrer algum erro
    """
    logging.info("Iniciando processo de webscraping SALIS em lote...")

    app = create_context()
    with app.app_context():
        df, col_cpf, col_status = carregar_ou_criar_planilha_salis(CAMINHO_EXCEL_SALIS)
        total = len(df)
        sucessos = 0
        nao_encontrados = 0
        pulados = 0
        falhas = 0

        logging.info(f"Total de linhas na planilha '{CAMINHO_EXCEL_SALIS}': {total}")
        if total == 0:
            logging.warning("Nenhum CPF encontrado na planilha.")
            return

        # Verifica se há pelo menos um CPF pendente antes de abrir o navegador
        indices_pendentes = [
            idx
            for idx, row in df.iterrows()
            if normalizar_cpf_apenas_numeros(row.get(col_cpf))
            and not _status_ja_preenchido(row.get(col_status))
        ]
        pulados = total - len(indices_pendentes)
        logging.info(
            f"CPFs pendentes para processar: {len(indices_pendentes)} (já com status/pulados: {pulados})"
        )
        if not indices_pendentes:
            logging.info("Todos os CPFs da planilha já possuem Status preenchido.")
            return

        download_folder = tempfile.mkdtemp(prefix="salis_lote_")
        driver = None

        try:
            driver = iniciar_chrome(download_path=download_folder)
            try:
                driver.execute_cdp_cmd(
                    "Page.setDownloadBehavior",
                    {"behavior": "allow", "downloadPath": download_folder},
                )
            except Exception:
                pass

            if not realizar_login_portal_antigo(driver):
                logging.error("Falha ao realizar login no Expresso.")
                return

            click_on_invisible_element(driver, (By.XPATH, '//*[text()="SALIS"]'))

            if not navigate_to_relatorio_individual(driver):
                logging.error("Falha ao navegar para 'Relatório Individual' no SALIS.")
                return

            for pos, idx in enumerate(indices_pendentes, start=1):
                cpf = str(df.at[idx, col_cpf] or "").strip()
                logging.info(f"[{pos}/{len(indices_pendentes)}] Consultando CPF: {cpf}")

                try:
                    caminho_pdf, motivo_falha = procurar_cpf(
                        driver=driver,
                        cpf=cpf,
                        download_folder=download_folder,
                        retornar_motivo=True,
                    )

                    if not caminho_pdf:
                        if motivo_falha == "não encontrado":
                            df.at[idx, col_status] = "não encontrado"
                            nao_encontrados += 1
                        else:
                            df.at[idx, col_status] = motivo_falha or "erro download"
                            falhas += 1
                        salvar_planilha_salis(df, CAMINHO_EXCEL_SALIS)
                        continue

                    ocorrencias = extrair_conteudo_pdf(caminho_pdf)
                    inseridos = popular_conteudo_pdf(
                        cpf=cpf,
                        ocorrencias=ocorrencias,
                        caminho_pdf=caminho_pdf,
                        usuario_id=15,
                    )

                    if inseridos > 0:
                        df.at[idx, col_status] = "sucesso"
                        sucessos += 1
                    else:
                        df.at[idx, col_status] = "não encontrado"
                        nao_encontrados += 1

                    salvar_planilha_salis(df, CAMINHO_EXCEL_SALIS)
                    logging.info(
                        f"CPF {cpf} concluído: {len(ocorrencias)} ocorrência(s) A/B/C/D lida(s), "
                        f"{inseridos} inserida(s) -> Status: '{df.at[idx, col_status]}'."
                    )
                except Exception as e:
                    logging.error(f"Falha ao processar CPF {cpf}: {e}")
                    df.at[idx, col_status] = resumir_erro_curto(e)
                    falhas += 1
                    salvar_planilha_salis(df, CAMINHO_EXCEL_SALIS)

                # Pequena pausa para evitar sobrecarga
                time.sleep(0.3)

        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
            if os.path.exists(download_folder):
                shutil.rmtree(download_folder, ignore_errors=True)

        logging.info("=" * 50)
        logging.info("PROCESSO CONCLUÍDO")
        logging.info(f"Total na planilha: {total}")
        logging.info(f"Pulados (já com Status): {pulados}")
        logging.info(f"Sucessos: {sucessos}")
        logging.info(f"Não encontrados / sem alterações: {nao_encontrados}")
        logging.info(f"Falhas: {falhas}")
        logging.info("=" * 50)


if __name__ == "__main__":
    processar_webscrap_lote()
