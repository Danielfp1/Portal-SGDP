"""Listas HTML do teor do despacho SUPLIC, no formato Access."""

from __future__ import annotations

import html
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any, Optional

from app.services.sistema_de_licenca_premio.utils import formatar_data_br

CLASSE_PARAGRAFO_LISTA = (
    '<p class="Texto_Justificado_Recuo_Primeira_Linha" '
    "style=\"font-family:'Times New Roman',Times,serif;font-size:12pt;\">"
)


def _parse_data(valor: Any) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if not texto:
        return None
    if len(texto) >= 10 and texto[4] == "-" and texto[7] == "-":
        try:
            return date.fromisoformat(texto[:10])
        except ValueError:
            return None
    if len(texto) >= 10 and texto[2] == "/" and texto[5] == "/":
        try:
            return datetime.strptime(texto[:10], "%d/%m/%Y").date()
        except ValueError:
            return None
    return None


def _somar_meses(inicio: date, meses: int) -> date:
    mes_idx = inicio.month - 1 + meses
    ano = inicio.year + mes_idx // 12
    mes = mes_idx % 12 + 1
    dia = min(inicio.day, monthrange(ano, mes)[1])
    return date(ano, mes, dia)


def _sufixo_lista(indice: int, total: int) -> str:
    if total <= 0:
        return ""
    if indice == total - 1:
        return "."
    if indice == total - 2:
        return "; e"
    return ";"


def _paragrafo_item(texto: str, sufixo: str, *, revisao_concessorio: bool) -> str:
    """
    Item da lista. Sem `revisao_concessorio`, a saída é a de sempre (Times 12 pt).
    No concessório, Inter 11 pt e a classe azul só no intervalo de datas.
    """
    if not revisao_concessorio:
        return f"{CLASSE_PARAGRAFO_LISTA}- {texto}{sufixo}</p>"
    corpo = (
        f'<span class="lp-revisao-sistema">{html.escape(texto, quote=True)}</span>'
    )
    return (
        '<p class="Texto_Justificado_Recuo_Primeira_Linha" '
        "style=\"font-family:'Inter',sans-serif;font-weight:300;font-size:11pt;"
        'line-height:1.5;">'
        f"- {corpo}{sufixo}</p>"
    )


def html_lista_quinquenios(quinquenios: Any, *, revisao_concessorio: bool = False) -> str:
    """Lista de períodos aquisitivos (`inicio`/`fim`). Sem itens → string vazia."""
    if not isinstance(quinquenios, list):
        return ""
    linhas: list[tuple[str, str]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        inicio = formatar_data_br(item.get("inicio"))
        fim = formatar_data_br(item.get("fim"))
        if not inicio or not fim:
            continue
        linhas.append((inicio, fim))
    total = len(linhas)
    if total == 0:
        return ""
    partes: list[str] = []
    for indice, (inicio, fim) in enumerate(linhas):
        partes.append(
            _paragrafo_item(
                f"{inicio} a {fim}",
                _sufixo_lista(indice, total),
                revisao_concessorio=revisao_concessorio,
            )
        )
    return "".join(partes)


def html_lista_periodos(
    inicio_gozo: Any,
    qtd_meses: Any,
    *,
    revisao_concessorio: bool = False,
) -> str:
    """
    Lista de gozo em fatias de até 3 meses a partir de `inicio_gozo`.
    O fim da fatia é o mesmo dia, somando os meses. A seguinte começa no dia seguinte.
    Sem data ou sem meses → string vazia. Não usa datas aquisitivas.
    """
    inicio = _parse_data(inicio_gozo)
    try:
        meses = int(qtd_meses or 0)
    except (TypeError, ValueError):
        meses = 0
    if inicio is None or meses <= 0:
        return ""

    periodos: list[tuple[date, date]] = []
    cursor = inicio
    restante = meses
    while restante > 0:
        chunk = 3 if restante >= 3 else restante
        fim = _somar_meses(cursor, chunk)
        periodos.append((cursor, fim))
        cursor = fim + timedelta(days=1)
        restante -= chunk

    total = len(periodos)
    partes: list[str] = []
    for indice, (ini, fim) in enumerate(periodos):
        texto = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        partes.append(
            _paragrafo_item(
                texto,
                _sufixo_lista(indice, total),
                revisao_concessorio=revisao_concessorio,
            )
        )
    return "".join(partes)


def trecho_quinquenios_interrompidos(ordinais: Any, evento_ficha: Any) -> str:
    """
    Oração da interrupção na prorrogação sem saldo.
    Sem ordinais → string vazia (não deixa 'sendo que o(s) quinquênio(s) foram interrompidos').
    """
    texto_ordinais = str(ordinais or "").strip()
    if not texto_ordinais:
        return ""
    ficha = str(evento_ficha or "").strip()
    return (
        f", sendo que o(s) {texto_ordinais} quinquênio(s) foram interrompidos "
        "por mais de 90 dias de Licenças médicas, conforme disciplina a Lei n° 13.910/01 "
        f"e ficha de análise evento&nbsp;{ficha}"
    )
