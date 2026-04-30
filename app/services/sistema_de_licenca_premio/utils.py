"""Utilitarios para o modulo sistema_de_licenca_premio."""

from __future__ import annotations


def formatar_data_br(valor: object) -> str:
    """
    Formata data para o padrao brasileiro DD/MM/YYYY.

    Regras:
    - None ou vazio -> ""
    - YYYY-MM-DD -> DD/MM/YYYY
    - Qualquer outro formato -> mantem o valor como string
    """
    raw = str(valor or "").strip()
    if not raw:
        return ""

    if len(raw) >= 10 and raw[4] == "-" and raw[7] == "-":
        return f"{raw[8:10]}/{raw[5:7]}/{raw[0:4]}"

    return raw
