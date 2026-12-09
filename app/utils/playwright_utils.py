import os
import re
import time
import logging

from playwright.async_api import (
    async_playwright,
    Page,
    Playwright,
    Frame,
    Browser,
    Locator,
    expect
)


def sync_acessar_rhnet(browser: Browser) -> Page:
    page = browser.new_page()

    page.goto("https://aplicacoes.expresso.go.gov.br/")
    page.get_by_placeholder("Digite seu nome de usuário").fill(os.getenv("USUARIO_EXPRESSO"))
    page.get_by_placeholder("Digite sua senha").fill(os.getenv("SENHA_EXPRESSO"))
    page.get_by_role("button", name=re.compile(r"^Entrar$", re.IGNORECASE)).click()

    # expect(page.get_by_role("heading", name="RHNet")).to_be_visible()
    page.locator("a").filter(has_text="RHNetSistema de Recursos").click()

    return page

def sync_get_dados_tabela_td(page: Page, table_locator: Locator) -> list[tuple[str, ...]]:
    try:
        rows = list()
        tr_locator = table_locator.first.locator("tbody tr") if table_locator.first.locator("tbody tr").count() != 0 else table_locator.first.locator("tr")

        for r in range(tr_locator.count()):
            row = tr_locator.nth(r)
            cells = row.locator("td").all_inner_texts() if row.locator("td").all_inner_texts() else []
            rows.append(cells)

        return rows

    except Exception as e:
        logging.error("Service error: get_table_rows. Não foi possível recuperar a lista da tabela, erro: %s", e)
        raise RuntimeError("Não foi possível recuperar a lista da tabela.")


async def iniciar_chrome(playwright: Playwright, headless: bool = True) -> Page:
    """
    Inicia a instância do Playwright e retorna a página (branca).

    Args:
        playwright (Playwright): Instância do Playwright.

    Returns:
        Page: Página aberta (em branco).
    """
    browser = await playwright.chromium.launch(channel="chrome", headless=headless)
    page = await browser.new_page()
    return page


async def acessar_rhnet(page: Page) -> Frame:
    """
    Acessa o RHNet por meio do Aplicações Expresso.

    Args:
        page (Page): Página do Playwright.

    Returns:
        Frame: Conteúdo da Frame "Principal".
    """
    await page.goto("https://aplicacoes.expresso.go.gov.br/")
    await page.get_by_placeholder("Digite seu nome de usuário").fill(os.getenv("USUARIO_EXPRESSO"))
    await page.get_by_placeholder("Digite sua senha").fill(os.getenv("SENHA_EXPRESSO"))
    await page.get_by_role("button", name=re.compile(r"^Entrar$", re.IGNORECASE)).click()
    # await expect(page.get_by_role("heading", name="RHNet")).to_be_visible()
    await page.locator("a").filter(has_text="RHNetSistema de Recursos").click()
    await page.locator("frame[name=\"menu\"]").wait_for(timeout=15000)

    return page


async def buscar_faltas_rhnet(page: Page, servidor_cpf: str, ocorrencia_identificador: str | int) -> list[dict]:
    """
    Busca uma ocorrência no RHNet. A página já deve estar na página de consulta pelo CPF.

    Args:
        page (Page): Página do Playwright.
        servidor_cpf (str): CPF do servidor.
        ocorrencia_identificador (str | int): Identificador da ocorrência.

    Returns:
        List[dict]: Lista das faltas daquela ocorrência. [{"dt.inicio": "", "dt_termino": "", "nro_faltas": ""}, {...}]
    """
    await expect(page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox")).to_have_count(1)
    await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox").fill(servidor_cpf)
    await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()

    if await page.locator("frame[name=\"principal\"]").content_frame.locator("#status").is_enabled():
        await page.locator("frame[name=\"principal\"]").content_frame.locator("#status").select_option("Ativado")

    await page.locator("frame[name=\"principal\"]").content_frame.locator("input[name=\"filtroGridRh\"]").fill(str(ocorrencia_identificador))
    await page.locator("frame[name=\"principal\"]").content_frame.locator("input[name=\"filtroGridRh\"]").press("Enter")
    await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("radio").click()
    async with page.expect_popup() as detalhes:
        await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar").nth(1).click()
        await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("cell", name="Todas Consultar").get_by_role("button").click()

    detalhes = await detalhes.value
    tabela = detalhes.locator("#tabelaDadosPeriodos")
    continuar = True
    while continuar:
        data = await tabela.locator("tbody tr").evaluate_all(
            """
                rows => rows.map(row =>
                    Array.from(row.querySelectorAll("td"))
                    .map(td => td.textContent.trim())
                )
            """
        )
        if data:
            data = [
                {"dt_inicio": o[1], "dt_termino": o[2], "nro_faltas": o[3]}
                for o in data
            ]
            continuar = False
    await detalhes.close()
    await page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Cancelar").click()
    return data