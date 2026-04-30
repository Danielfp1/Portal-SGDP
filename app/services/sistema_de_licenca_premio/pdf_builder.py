"""Builder de PDF da ficha de analise (template HTML -> PDF)."""

from __future__ import annotations

import logging
from typing import Any

from flask import render_template
from playwright.sync_api import Playwright, sync_playwright

from app.services.sistema_de_licenca_premio.utils import formatar_data_br


def build_ficha_de_analise_pdf(dados: dict[str, Any] | None) -> bytes:
    """
    Converte o template HTML da ficha de analise em PDF.

    Args:
        dados: Dicionario com a estrutura esperada pelo template.

    Returns:
        bytes: Conteudo binario do PDF gerado.
    """
    payload = dados or {}
    html = render_template(
        "sistema_de_licenca_premio/pdf/ficha_de_analise.html",
        dados=payload,
        formatar_data_br=formatar_data_br,
    )

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            page.set_content(html, wait_until="networkidle")
            pdf_bytes = page.pdf(
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )

            context.close()
            browser.close()
            return pdf_bytes
    except Exception as error:
        logging.exception("Erro ao gerar PDF da ficha de analise.")
        raise RuntimeError("Nao foi possivel gerar o PDF da ficha de analise.") from error
