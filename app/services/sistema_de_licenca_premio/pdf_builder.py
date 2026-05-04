"""Builder de PDF da ficha de analise (template HTML -> PDF)."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any, Iterable

from dateutil.relativedelta import relativedelta
from flask import render_template
from playwright.sync_api import Playwright, sync_playwright

from app.services.sistema_de_licenca_premio.utils import formatar_data_br


# =================================================================================================================================================================
# Helpers de data e duracao
# =================================================================================================================================================================


def _parse_data(valor: Any) -> date | None:
    """
    Converte valores em ``date``.

    Aceita:
    - ``date`` / ``datetime``
    - ISO ``YYYY-MM-DD``
    - Brasileiro ``DD/MM/YYYY``

    Retorna ``None`` para entradas vazias ou invalidas.
    """
    if valor in (None, ""):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor

    raw = str(valor).strip()
    if not raw:
        return None

    formatos = ("%Y-%m-%d", "%d/%m/%Y")
    for formato in formatos:
        try:
            return datetime.strptime(raw, formato).date()
        except ValueError:
            continue
    return None


def _somar_dias_intervalos(intervalos: Iterable[dict[str, Any]] | None) -> int:
    """
    Soma a quantidade de dias dos intervalos informados.

    Cada item deve ter ``data_de_inicio`` e ``data_de_termino``. O dia inicial
    e contabilizado (``(fim - inicio).days + 1``). Itens sem datas validas ou
    com fim anterior ao inicio sao ignorados.
    """
    if not intervalos:
        return 0

    total = 0
    for item in intervalos:
        if not isinstance(item, dict):
            continue
        inicio = _parse_data(item.get("data_de_inicio"))
        fim = _parse_data(item.get("data_de_termino"))
        if not inicio or not fim or fim < inicio:
            continue
        total += (fim - inicio).days + 1
    return total


def _dias_para_anos_meses_dias(dias: int) -> tuple[int, int, int]:
    """
    Converte total de dias em ``(anos, meses, dias_restantes)``.

    Usa as mesmas convencoes do calculo de Licenca-Premio (1 ano = 365 dias,
    1 mes = 30 dias) para manter consistencia com o resto do modulo.
    """
    if dias is None or dias <= 0:
        return 0, 0, 0
    anos, resto_anos = divmod(int(dias), 365)
    meses, dias_restantes = divmod(resto_anos, 30)
    return anos, meses, dias_restantes


def _formatar_anos_meses_dias(anos: int, meses: int, dias: int) -> str:
    """Formata a tripla em string ``"X anos Y meses Z dias"``."""
    return f"{int(anos)} anos {int(meses)} meses {int(dias)} dias"


def calcular_averbacao_formatada(averbacoes: Iterable[dict[str, Any]] | None) -> str:
    """
    Soma os intervalos de averbacao e retorna ``"X anos Y meses Z dias"``.

    Aceita entrada vazia e devolve ``"0 anos 0 meses 0 dias"``.
    """
    dias = _somar_dias_intervalos(averbacoes)
    anos, meses, dias_restantes = _dias_para_anos_meses_dias(dias)
    return _formatar_anos_meses_dias(anos, meses, dias_restantes)


def calcular_afastamento_soma_formatada(afastamentos: Iterable[dict[str, Any]] | None) -> str:
    """
    Soma os intervalos de afastamento e retorna ``"X anos Y meses Z dias"``.

    Aceita entrada vazia e devolve ``"0 anos 0 meses 0 dias"``.
    """
    dias = _somar_dias_intervalos(afastamentos)
    anos, meses, dias_restantes = _dias_para_anos_meses_dias(dias)
    return _formatar_anos_meses_dias(anos, meses, dias_restantes)


def calcular_tempo_total_formatado(
    data_inicio_vinculo: Any,
    data_referencia: Any,
    averbacoes: Iterable[dict[str, Any]] | None,
) -> str:
    """
    Calcula o tempo total ``(referencia - inicio_vinculo) + averbacao``.

    Usa ``relativedelta`` para obter componentes de calendario corretos. Se
    ``data_inicio_vinculo`` ou ``data_referencia`` forem invalidas, devolve
    ``"0 anos 0 meses 0 dias"``. Quando ``data_referencia`` nao for informada,
    assume a data atual.
    """
    inicio = _parse_data(data_inicio_vinculo)
    referencia = _parse_data(data_referencia) or date.today()
    if not inicio or referencia < inicio:
        return _formatar_anos_meses_dias(0, 0, 0)

    dias_averbacao = _somar_dias_intervalos(averbacoes)
    inicio_ajustado = inicio - timedelta(days=dias_averbacao)

    delta = relativedelta(referencia, inicio_ajustado)
    return _formatar_anos_meses_dias(delta.years, delta.months, delta.days)


def _aplicar_calculos_de_tempo(payload: dict[str, Any]) -> None:
    """
    Popula ``averbacao``, ``afastamento_soma`` e ``tempo_total`` no payload.

    Preserva valores ja formatados (strings nao vazias), permitindo que o
    mock de preview continue exibindo seus textos sem recalcular.
    """
    averbacoes = payload.get("averbacoes") or []
    afastamentos = payload.get("afastamentos") or []

    if not (isinstance(payload.get("averbacao"), str) and payload["averbacao"].strip()):
        payload["averbacao"] = calcular_averbacao_formatada(averbacoes)

    if not (isinstance(payload.get("afastamento_soma"), str) and payload["afastamento_soma"].strip()):
        payload["afastamento_soma"] = calcular_afastamento_soma_formatada(afastamentos)

    if not (isinstance(payload.get("tempo_total"), str) and payload["tempo_total"].strip()):
        payload["tempo_total"] = calcular_tempo_total_formatado(
            payload.get("data_inicio_vinculo"),
            payload.get("data_referencia"),
            averbacoes,
        )


# =================================================================================================================================================================
# Builder principal
# =================================================================================================================================================================


def build_ficha_de_analise_pdf(dados: dict[str, Any] | None) -> bytes:
    """
    Converte o template HTML da ficha de analise em PDF.

    Args:
        dados: Dicionario com a estrutura esperada pelo template.

    Returns:
        bytes: Conteudo binario do PDF gerado.
    """
    payload = dict(dados or {})
    _aplicar_calculos_de_tempo(payload)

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
