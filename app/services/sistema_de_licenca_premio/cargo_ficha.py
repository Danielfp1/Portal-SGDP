"""Cargo do despacho, com a mesma montagem do card da ficha."""

from __future__ import annotations

import re
from typing import Any

_LETRAS_NIVEL_ADM = {"H-I": "H", "I-I": "I", "J-I": "J"}
_PARAGRAFO_FUNCAO_RE = re.compile(
    r"<p\b[^>]*>\s*Função:\s*@funcao@\.?\s*</p>\s*",
    re.IGNORECASE,
)


def _letra_nivel_referencia(nivel_salarial: Any) -> str:
    """Letra de salário do vínculo. H-I, I-I e J-I viram H, I e J."""
    letra = str(nivel_salarial or "").strip()
    return _LETRAS_NIVEL_ADM.get(letra, letra)


def formatar_cargo_ficha(cargo: Any, nivel_salarial: Any = None) -> str:
    """
    Monta o cargo exibido na ficha e nos despachos.

    O pedaço do nome segue a mesma montagem de {CARGO_CLASSE} do Goiás Prev.
    Com letra de salário, o pedaço de {NIVEL} entra depois, separado por vírgula.
    """
    texto = str(cargo or "").strip()
    if not texto or texto == "-":
        return texto or "-"

    cargo_upper = texto.upper()
    match_assistente = re.search(r"Professor Assistente\s+([A-Z])", texto, re.IGNORECASE)
    if match_assistente:
        cargo_formatado = f'Professor Assistente, Nível "{match_assistente.group(1).upper()}"'
    elif "PROFESSOR" in cargo_upper and "-" in texto:
        cargo_formatado = re.sub(r"\s*-\s*", ", Classe ", texto, count=1)
    else:
        cargo_formatado = texto
    cargo_formatado = re.sub(r",\s*$", "", cargo_formatado)

    letra = _letra_nivel_referencia(nivel_salarial)
    if not letra:
        return cargo_formatado

    tecnico = "AGENTE ADMINISTRATIVO EDUCACIONAL TÉCNICO" in cargo_upper
    professor_sem_assistente = "PROFESSOR" in cargo_upper and "PROFESSOR ASSISTENTE" not in cargo_upper
    if professor_sem_assistente or tecnico:
        nivel = f'Nível "{letra}"'
    else:
        nivel = f'Referência "{letra}"'
    return f"{cargo_formatado}, {nivel}"


def remover_paragrafo_funcao(html_template: str) -> str:
    """Tira a linha Função do endereçamento quando a modulação não tem função."""
    return _PARAGRAFO_FUNCAO_RE.sub("", html_template)
