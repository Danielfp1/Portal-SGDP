"""Builder de PDF da ficha de analise e da modulacao GEMOS (template HTML -> PDF)."""

from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta
from typing import Any, Iterable

from dateutil.relativedelta import relativedelta
from flask import render_template
from playwright.sync_api import sync_playwright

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


_CLASSES_PROFESSOR = {1: "I", 2: "II", 3: "III", 4: "IV"}
_NIVEIS_ASSISTENTE = {5: "A", 6: "B", 7: "C", 8: "D"}
_RE_CLASSE_P = re.compile(
    r"(?:p[\s\-]?|professor[\s\-]*)(iv|iii|ii|i)\b",
    re.IGNORECASE,
)


def _classe_romana_no_nome(cargo_nome: str) -> str | None:
    """Extrai I–IV de nomes como P-IV ou Professor - III."""
    match = _RE_CLASSE_P.search((cargo_nome or "").strip())
    if not match:
        return None
    romano = match.group(1).upper()
    if romano in {"I", "II", "III", "IV"}:
        return romano
    return None


def formatar_cargo_relatorio_de_modulacao(
    cargo_id: Any,
    cargo_nome: str | None,
    nivel_salarial: str | None,
) -> str:
    """
    Monta o texto do cargo no Relatório de Modulação.

    P-I a P-IV (ids 1–4 ou nome): Professor, Classe {I–IV}. Nível {nivel_salarial}.
    Assistente (ids 5–8): Professor, Nível {A–D}, Referência {nivel_salarial}.
    Demais: {cargo}, Referência {nivel_salarial}.
    """
    nivel = (str(nivel_salarial).strip() if nivel_salarial not in (None, "") else "")
    cargo_id_int: int | None
    try:
        cargo_id_int = int(cargo_id) if cargo_id not in (None, "") else None
    except (TypeError, ValueError):
        cargo_id_int = None

    classe = _CLASSES_PROFESSOR.get(cargo_id_int) if cargo_id_int is not None else None
    if classe is None:
        classe = _classe_romana_no_nome(cargo_nome or "")

    if classe:
        return f"Professor, Classe {classe}. Nível {nivel}".strip()

    if cargo_id_int in _NIVEIS_ASSISTENTE:
        letra = _NIVEIS_ASSISTENTE[cargo_id_int]
        return f"Professor, Nível {letra}, Referência {nivel}".strip()

    descricao = (cargo_nome or "Cargo").strip() or "Cargo"
    return f"{descricao}, Referência {nivel}".strip()


# =================================================================================================================================================================
# Playwright / Chrome do sistema (dev e executavel PyInstaller)
# =================================================================================================================================================================


def _launch_chrome_headless(playwright):
    """
    Abre o Google Chrome ja instalado no Windows.

    Evita empacotar Chromium no instalador e nao depende da pasta Z.
    Sem Chrome na maquina, o Playwright falha com mensagem de canal ausente.
    """
    logging.info("LP PDF: Chrome do sistema (channel=chrome)")
    return playwright.chromium.launch(
        headless=True,
        channel="chrome",
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )


# =================================================================================================================================================================
# Builder principal
# =================================================================================================================================================================


def _detalhe_erro_ascii(error: Exception) -> str:
    return str(error).encode("ascii", "backslashreplace").decode("ascii")


def _log_erro_pdf(mensagem: str, error: Exception) -> None:
    logging.error("%s [%s] %s", mensagem, type(error).__name__, _detalhe_erro_ascii(error))


def _html_para_pdf(html: str, mensagem_erro: str, **pdf_kwargs) -> bytes:
    """Converte HTML em PDF A4 via Playwright."""
    try:
        with sync_playwright() as playwright:
            browser = _launch_chrome_headless(playwright)
            context = browser.new_context()
            page = context.new_page()

            page.set_content(html, wait_until="networkidle")
            opcoes_pdf = {
                "format": "A4",
                "print_background": True,
                "prefer_css_page_size": True,
            }
            opcoes_pdf.update(pdf_kwargs)
            pdf_bytes = page.pdf(**opcoes_pdf)

            context.close()
            browser.close()
            return pdf_bytes
    except Exception as error:
        _log_erro_pdf(mensagem_erro, error)
        raise RuntimeError(f"{mensagem_erro} {_detalhe_erro_ascii(error)}") from error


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
    return _html_para_pdf(html, "Nao foi possivel gerar o PDF da ficha de analise.")


def build_relatorio_de_modulacao_pdf(dados: dict[str, Any] | None) -> bytes:
    """
    Converte o template HTML do relatório de modulação em PDF.

    O rodapé (Gerado em / Usuário / Página N) é injetado via Playwright
    display_header_footer porque @page @bottom-left não é suportado pelo Chromium.
    """
    payload = dict(dados or {})
    payload["cargo_formatado"] = formatar_cargo_relatorio_de_modulacao(
        payload.get("cargo_id"),
        payload.get("CARGO"),
        payload.get("nivel_salarial"),
    )
    if not payload.get("gerado_em"):
        payload["gerado_em"] = datetime.now().strftime("%d/%m/%Y às %H:%M")

    gerado_em = payload["gerado_em"]
    usuario = payload.get("usuario") or ""

    footer_template = (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:7pt;'
        "width:100%;padding:0 8mm;box-sizing:border-box;"
        'display:flex;justify-content:space-between;align-items:center;">'
        f"<span>Gerado em {gerado_em} &nbsp;&nbsp;&nbsp; Usu&#225;rio: {usuario}</span>"
        '<span>P&#225;gina <span class="pageNumber"></span></span>'
        "</div>"
    )

    html = render_template(
        "sistema_de_licenca_premio/pdf/relatorio_de_modulacao.html",
        dados=payload,
    )

    return _html_para_pdf(
        html,
        "Nao foi possivel gerar o PDF do relatorio de modulacao.",
        landscape=True,
        display_header_footer=True,
        header_template="<div></div>",
        footer_template=footer_template,
        margin={"top": "12mm", "right": "8mm", "bottom": "15mm", "left": "8mm"},
    )
