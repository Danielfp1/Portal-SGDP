import json
import logging
import re
import sys
import os

from pathlib import Path
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from app.config.config import db
from app.config.config import create_context
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from utils.selenium_utils import iniciar_chrome, switch_to_frame
from utils.sei_utils import realizar_login_with_credentials, trocar_unidade, buscar_processo, abrir_arvore
from app.services.sistema_de_progressao_promove.importar_progressao.extracao_documentos_service import identificar_documento, extrair_dados_documentos_service

ACELERADORES = {
    "PROMOVE - Aperfeiçoamento - Chefia": "_PROMOVE___Aperfeicoamento___Chefia",
    "PROMOVE - Aperfeiçoamento - Servidor": "_PROMOVE___Aperfeicoamento___Servidor",
    "PROMOVE - Assunção de Responsabilidades - Atuações Mensais - Contratos ou Convênios - Chefia": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Mensais___Contratos_ou_Convenios___Chefia",
    "PROMOVE - Assunção de Responsabilidades - Atuações Mensais - Contratos ou Convênios - Servidor": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Mensais___Contratos_ou_Convenios___Servidor",
    "PROMOVE - Assunção de Responsabilidades - Atuações Mensais - Geral - Chefia": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Mensais___Geral___Chefia",
    "PROMOVE - Assunção de Responsabilidades - Atuações Mensais - Geral - Servidor": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Mensais___Geral___Servidor",
    "PROMOVE - Assunção de Responsabilidades - Atuações Únicas - Chefia": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Unicas___Chefia",
    "PROMOVE - Assunção de Responsabilidades - Atuações Únicas - Comissão": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Unicas___Comissao",
    "PROMOVE - Assunção de Responsabilidades - Atuações Únicas - Servidor": "_PROMOVE___Assuncao_de_Responsabilidades___Atuacoes_Unicas___Servidor",
    "PROMOVE - Titulação Acadêmica - Geral - Chefia": "_PROMOVE___Titulacao_Academica___Geral___Chefia",
    "PROMOVE - Titulação Acadêmica - Geral - Comissão": "_PROMOVE___Titulacao_Academica___Geral___Comissao",
    "PROMOVE - Titulação Acadêmica - Geral - Servidor": "_PROMOVE___Titulacao_Academica___Geral___Servidor",
}


PASTA_DESTINO = Path(r"C:\Users\06343161171\Documents\IMPORTACAO_PROMOVE")
NOME_ARQUIVO_JSON = "dados_extraidos.json"


def src_visualizacao(driver) -> str:
    """Retorna o src do iframe ifrVisualizacao (o driver deve estar no frame ifrConteudoVisualizacao)."""
    return driver.find_element(By.ID, "ifrVisualizacao").get_attribute("src") or ""


def capturar_html_documento(driver, id_documento: str, src_anterior: str, timeout: int = 30) -> str:
    """
    Aguarda o documento clicado na árvore carregar no ifrVisualizacao e retorna o HTML dele.
    Ao final, volta o foco para o frame da árvore (ifrArvore).
    """
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrConteudoVisualizacao"))

    # Garante que o iframe já mostra o documento clicado, e não o anterior
    espera = WebDriverWait(driver, timeout, ignored_exceptions=(NoSuchElementException, StaleElementReferenceException))
    if id_documento:
        espera.until(lambda d: f"id_documento={id_documento}" in src_visualizacao(d))
    else:
        espera.until(lambda d: src_visualizacao(d) and src_visualizacao(d) != src_anterior)

    switch_to_frame(driver, (By.ID, "ifrVisualizacao"))
    WebDriverWait(driver, timeout).until(lambda d: d.execute_script("return document.readyState") == "complete")
    html = driver.page_source

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrArvore"))
    return html


def src_atual(driver) -> str:
    """Retorna o src atual do ifrVisualizacao a partir do frame da árvore, voltando para ela em seguida."""
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrConteudoVisualizacao"))
    try:
        return src_visualizacao(driver)
    except NoSuchElementException:
        return ""
    finally:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.ID, "ifrArvore"))


def salvar_json_processo(pasta: Path) -> dict:
    """
    Lê os HTMLs PROMOVE salvos na pasta do processo (SEI_<evento><sufixo>.html), extrai os dados com o service de
    importação da progressão e grava o resultado em dados_extraidos.json na mesma pasta. Retorna o resultado da extração.
    """
    nomes_por_sufixo = {sufixo: nome for nome, sufixo in ACELERADORES.items()}

    documentos = []
    for arquivo in pasta.glob("SEI_*.html"):
        achado = re.match(r"^SEI_(\d+)(_PROMOVE_.+)$", arquivo.stem)
        if not achado or achado.group(2) not in nomes_por_sufixo:
            continue

        tipo, papel = identificar_documento(nomes_por_sufixo[achado.group(2)])
        if not tipo:
            continue

        documentos.append({
            "evento": achado.group(1),
            "id_documento": "",
            "tipo": tipo,
            "papel": papel,
            "html": arquivo.read_text(encoding="utf-8"),
        })

    resultado = extrair_dados_documentos_service(documentos)
    destino = pasta / NOME_ARQUIVO_JSON
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=4), encoding="utf-8")
    logging.info(f"Processo {pasta.name}: {len(resultado['aceleradores'])} acelerador(es), {len(resultado['avisos'])} aviso(s) -> {destino}")
    return resultado


def baixar_processos():
    """
    Função responsável por percorrer os documentos PROMOVE dos processos que precisam ser importados para o sistema
    de progressão promove, salvando o HTML de cada documento e gerando o JSON com os dados extraídos (dados_extraidos.json)
    """
    caminho = r"C:\Users\06343161171\Desktop\PROCESSOS_IMPORTAR_PROMOVE.xlsx"
    df_processos = pd.read_excel(caminho)

    # Coluna como texto: resolve o aviso de dtype
    df_processos["STATUS"] = df_processos["STATUS"].fillna("").astype(str)

    # Filtra só para iterar; o df completo é o que será salvo
    pendentes = df_processos[~df_processos["STATUS"].str.contains("sucesso", case=False)]

    if pendentes.empty:
        logging.info("Não existe nenhum processo para extrair ou todos foram extraídos com sucesso.")
        return

    logging.info("Iniciando webdriver....")
    try:
        with iniciar_chrome() as driver:
            realizar_login_with_credentials(
                driver,
                os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP"),
                os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP"),
            )

            for index, row in pendentes.iterrows():
                processo = row["PROCESSO"]  # definido antes do try interno, para o except poder usar
                try:
                    processo = str(int(processo))

                    pasta = PASTA_DESTINO / processo
                    pasta.mkdir(parents=True, exist_ok=True)

                    trocar_unidade(driver, "SEDUC/CSEF-23850")
                    buscar_processo(driver, processo)

                    switch_to_frame(driver, (By.ID, "ifrArvore"))
                    abrir_arvore(driver)
                    elements = driver.find_elements(By.CLASS_NAME, "infraArvoreNo")

                    for element in elements:
                        achado = re.match(r"^(PROMOVE - .+?)\s*(\d{8,9})$", element.text.strip())
                        if not achado:
                            continue

                        titulo = element.get_attribute("title")
                        if "Documento Cancelado" in titulo:
                            continue
                        
                        nome, evento = achado.group(1).strip(), achado.group(2)
                        if nome not in ACELERADORES:
                            logging.warning(f"Processo {processo}: documento '{nome}' ({evento}) não mapeado em ACELERADORES.")
                            continue

                        # Já salvo? Não precisa abrir o documento de novo
                        arquivo = pasta / f"SEI_{evento}{ACELERADORES[nome]}.html"
                        if arquivo.exists():
                            continue

                        # O nó da árvore tem id "span<id_documento>"; usado para saber quando o documento carregou
                        id_documento = re.sub(r"\D", "", element.get_attribute("id") or "")
                        src_anterior = "" if id_documento else src_atual(driver)

                        element.click()
                        html = capturar_html_documento(driver, id_documento, src_anterior)
                        arquivo.write_text(html, encoding="utf-8")

                    resultado = salvar_json_processo(pasta)

                    logging.info(f"Dados do processo {processo} extraídos com sucesso!")
                    df_processos.at[index, "STATUS"] = f"Dados extraídos com sucesso ({len(resultado['avisos'])} aviso(s))."

                except Exception as e:
                    logging.exception(f"Não foi possível extrair os dados do processo {processo}")
                    df_processos.at[index, "STATUS"] = f"Erro: {e}"
                    driver.switch_to.default_content()  # garante que o próximo processo comece do frame principal
    finally:
        logging.info("Salvando o resultado....")
        df_processos.to_excel(caminho, index=False)


if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():

        baixar_processos()
