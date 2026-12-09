# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import datetime
import re

# Imports de terceiros
import requests
from rapidocr_onnxruntime import RapidOCR
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common import exceptions

# Imports locais
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, wait_for_staleness_or_timeout, switch_to_frame, get_table_data, select_option, send_keys, alert_is_present, remove_implicit_wait_for
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_REFERENCIAS, PATH_REFERENCIAS_MODULACAO


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_referencias() -> tuple:
    """
    Extrai as referencias da folha de pagamento visíveis no RHNet e lê o calendário de modulação publicado como imagem
    no site da modulação.

    Returns:
        tuple: Lista de dicionários com as referencias da folha e lista com o calendário de modulação (vazia quando a
        imagem não pôde ser lida).
    """

    # Inicia o driver
    with iniciar_chrome() as driver:
        driver.maximize_window()
        # Realiza o login
        realizar_login(driver)
        # realizar_login_portal_antigo(driver)

        # Entra no RHNet
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

        # Muda para o frame principal
        switch_to_frame(driver, (By.NAME, "principal"))

        # Busca a referência
        span = driver.find_element(By.XPATH, '//*[@id="textoPadraoPaginaInicial"]/p[1]/span[2]').text
        mes = re.search(r'(\w+)', span).group(0).upper()
        ano = re.search(r'(\d{4})', span).group(0)

        # Busca a tabela
        table_data = get_table_data(driver, (By.XPATH, '//*[@id="textoPadraoPaginaInicial"]/div/table/tbody'))[1:]

        # Organiza os dados
        referencias = [
            {
                "mes": mes_para_numero[mes],
                "ano": ano,
                "comparativos_de_diferencas": table_data[0][1],
                "comparativos": table_data[1][1],
                "bloqueios": table_data[2][1],
                "entrega_tesouro": table_data[3][1],
            }
        ]

        # Lê o calendário de modulação. Uma falha aqui só vai para o log, para não impedir a gravação das referências da folha
        referencias_modulacao = []
        try:

            # O calendário do mês é a imagem de fundo do "#canvas .imageCol" na página de login da modulação
            driver.get("https://modulacao.educacao.go.gov.br")
            fundo = driver.find_element(By.CSS_SELECTOR, "#canvas .imageCol").value_of_css_property("background-image")
            imagem = requests.get(re.search(r'url\("?(.*?)"?\)', fundo).group(1)).content

            # Lê a imagem. Cada resultado é [caixa, texto, confiança], com uma célula da tabela por resultado. O OCR perde
            # acentos e espaços ("Novembrode2026", "Ateodia10/11"), mas lê os números certos
            resultado, _ = RapidOCR()(imagem)

            # O título traz o mês e o ano, como "Novembro de 2026". O mês é achado pelas três primeiras letras, que não têm acento
            mes_modulacao, ano_modulacao = re.search(r"(\w+)\s*de\s*(\d{4})", " ".join(texto for _, texto, _ in resultado)).groups()
            referencia_modulacao = {
                "mes": next(numero for nome, numero in mes_para_numero.items() if nome[:3] == mes_modulacao[:3].upper()),
                "ano": ano_modulacao,
                "modulacao": None,
                "bloqueio_sige": None,
                "validacoes_finais": None,
                "comparativo": None,
            }

            # Cada célula com uma data (dd/mm) é o prazo de uma etapa, e a etapa é a célula à esquerda, na mesma altura
            for caixa, texto, _ in resultado:
                data = re.search(r"\d{1,2}/\d{1,2}", texto)
                if not data:
                    continue
                meio = (caixa[0][1] + caixa[2][1]) / 2
                etapa = " ".join(t for c, t, _ in resultado if c[2][0] < caixa[0][0] and c[0][1] <= meio <= c[2][1]).lower()
                if "modula" in etapa:
                    referencia_modulacao["modulacao"] = data.group(0)
                elif "bloqueio" in etapa:
                    referencia_modulacao["bloqueio_sige"] = data.group(0)
                elif "valida" in etapa:
                    referencia_modulacao["validacoes_finais"] = data.group(0)
                elif "compara" in etapa:
                    referencia_modulacao["comparativo"] = data.group(0)

            # Avisa quando alguma etapa não foi encontrada, como quando o texto da imagem muda
            if None in referencia_modulacao.values():
                logging.warning(f"Calendário de modulação lido pela metade: {referencia_modulacao}")
            referencias_modulacao.append(referencia_modulacao)

        except Exception as e:
            logging.error(f"Erro ao ler o calendário de modulação: {e}\n{traceback.format_exc()}")

        # Retorna as referencias
        return referencias, referencias_modulacao
    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_referencias() -> dict:
    """
    Inicia o webscraping, extrai as referencias do sistema RHNet e o calendário do site da modulação e exporta cada um
    para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo referencias.")
    referencias, referencias_modulacao = _extrair_referencias()

    logging.info("Exportando referencias para Excel.")
    exportar_para_excel(referencias, PATH_REFERENCIAS)
    exportar_para_excel(referencias_modulacao, PATH_REFERENCIAS_MODULACAO)

    logging.info("Referências extraídas com sucesso.")
    return {"message": "Referências extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}