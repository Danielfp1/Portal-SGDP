# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
import os
import re
import shutil
import tempfile
import time
from datetime import date, datetime

import fitz  # PyMuPDF
from pypdf import PdfReader
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from sqlalchemy import or_

from app.config.db import db
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.selenium_utils import (
    click_on_invisible_element,
    iniciar_chrome,
    switch_to_frame,
)

# =================================================================================================================================================================
# Constantes e Padrões do SALIS
# =================================================================================================================================================================

BASE_DIR_PDF_SALIS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdf_salis"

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
    Lê o conteúdo de TODAS as páginas do PDF baixado do SALIS e extrai as ocorrências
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
    - O período da ocorrência deve ser posterior ou igual à data_inicio do vínculo.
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
    data_de_termino e tipo_de_ocorrencia equivalente (em AfastamentosLp ou Ocorrencia).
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
    vinculo_id: int | None = None,
) -> int:
    """
    Popula a tabela AfastamentosLp (SGDP_SISTEMA_LP_AFASTAMENTOS) com as ocorrências
    extraídas do PDF do SALIS (tipos A, B, C e D) apenas para o vínculo selecionado
    (ou para os vínculos ativos caso vinculo_id não seja informado).
    """
    if not ocorrencias:
        return 0

    if vinculo_id is not None:
        vinculo_unico = db.session.get(Vinculo, int(vinculo_id))
        vinculos_alvo = [vinculo_unico] if vinculo_unico else []
    else:
        vinculos_alvo = buscar_vinculos_ativos_por_cpf(cpf)

    if not vinculos_alvo:
        logging.warning(f"Nenhum vínculo encontrado para o CPF {cpf} (vinculo_id={vinculo_id}).")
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

        for vinculo in vinculos_alvo:
            if not _periodo_ocorrencia_valido_para_vinculo(oc, vinculo):
                continue

            chave_insercao = (vinculo.id, dt_inicio, dt_fim, tipo_codigo)
            if chave_insercao in chaves_lote:
                continue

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
                usuario_id=usuario_id,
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
    no modal de Cadastro Manual de Ocorrências (GEVAN).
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
        try:
            driver.execute_cdp_cmd(
                "Page.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": download_folder},
            )
        except Exception:
            pass

        if not realizar_login_portal_antigo(driver):
            return {
                "status": "error",
                "message": "Falha ao realizar login no Expresso.",
            }

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="SALIS"]'))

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
        inseridos = popular_conteudo_pdf(
            cpf=cpf_digits,
            ocorrencias=ocorrencias,
            caminho_pdf=caminho_pdf,
            usuario_id=usuario_id or 15,
            vinculo_id=int(vinculo_id) if vinculo_id else None,
        )

        if inseridos > 0:
            msg = (
                f"Consulta SALIS concluída com sucesso! "
                f"{len(ocorrencias)} licença(s) A/B/C/D encontrada(s) no PDF e "
                f"{inseridos} nova(s) ocorrência(s) inserida(s) para este vínculo."
            )
        elif len(ocorrencias) > 0:
            msg = (
                f"Consulta SALIS concluída: {len(ocorrencias)} licença(s) A/B/C/D encontrada(s) no PDF, "
                f"mas nenhuma nova ocorrência precisou ser inserida (já cadastradas ou anteriores à data de início do vínculo)."
            )
        else:
            msg = "Consulta SALIS concluída: nenhuma licença válida dos tipos A, B, C ou D foi encontrada no PDF."

        return {
            "status": "success",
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
