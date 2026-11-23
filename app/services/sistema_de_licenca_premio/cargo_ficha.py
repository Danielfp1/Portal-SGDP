"""Cargo da ficha, dos despachos e do relatório de modulação."""

from __future__ import annotations

import re
from typing import Any

_LETRAS_NIVEL_ADM = {"H-I": "H", "I-I": "I", "J-I": "J"}
_CLASSES_PROFESSOR = {1: "I", 2: "II", 3: "III", 4: "IV"}
_NIVEIS_ASSISTENTE = {5: "A", 6: "B", 7: "C", 8: "D"}
_RE_SUFIXO_LEI = re.compile(r"\s+-\s+(?:\d{1,3}(?:\.\d{3})+|\d+)(?:/\d+)?$")
_RE_CLASSE_NOME = re.compile(
    r"^(?:p[\s\-]?|professor[\s\-]*)(iv|iii|ii|i)$",
    re.IGNORECASE,
)
_RE_ASSISTENTE = re.compile(r"Professor Assistente\s+([A-Z])", re.IGNORECASE)
_PARAGRAFO_FUNCAO_RE = re.compile(
    r"<p\b[^>]*>\s*Função:\s*@funcao@\.?\s*</p>\s*",
    re.IGNORECASE,
)


def _letra_nivel_referencia(nivel_salarial: Any) -> str:
    """Letra de salário do vínculo. H-I, I-I e J-I viram H, I e J."""
    letra = str(nivel_salarial or "").strip()
    return _LETRAS_NIVEL_ADM.get(letra, letra)


def _cargo_id_int(cargo_id: Any) -> int | None:
    if cargo_id in (None, ""):
        return None
    try:
        return int(cargo_id)
    except (TypeError, ValueError):
        return None


def _cortar_numero_da_lei(texto: str) -> str:
    """Tira o sufixo final ` - ` quando ele é só o número da lei."""
    return _RE_SUFIXO_LEI.sub("", texto).strip()


def _rotulo_letra_salario(
    cargo_upper: str,
    letra: str,
    eh_professor_classe: bool,
    eh_assistente: bool,
) -> str:
    """Nível para técnico e professor; Referência para assistente e os demais."""
    if eh_assistente:
        return f'Referência "{letra}"'
    tecnico = "AGENTE ADMINISTRATIVO EDUCACIONAL TÉCNICO" in cargo_upper
    professor_sem_assistente = eh_professor_classe or (
        "PROFESSOR" in cargo_upper and "PROFESSOR ASSISTENTE" not in cargo_upper
    )
    if professor_sem_assistente or tecnico:
        return f'Nível "{letra}"'
    return f'Referência "{letra}"'


def formatar_cargo_ficha(
    cargo: Any,
    nivel_salarial: Any = None,
    cargo_id: Any = None,
) -> str:
    """
    Monta o cargo da ficha, dos despachos e do relatório de modulação.

    Corta o número da lei no fim do nome, troca classe e assistente, e
    acrescenta a letra de salário. Sem cargo_id, o nome basta.
    """
    texto = _cortar_numero_da_lei(str(cargo or "").strip())
    cargo_id_int = _cargo_id_int(cargo_id)
    if (not texto or texto == "-") and cargo_id_int is None:
        return texto or "-"

    cargo_upper = texto.upper()
    eh_assistente = False
    eh_professor_classe = False
    classe_por_id = _CLASSES_PROFESSOR.get(cargo_id_int) if cargo_id_int is not None else None

    if classe_por_id:
        cargo_formatado = f"Professor, Classe {classe_por_id}"
        eh_professor_classe = True
    elif cargo_id_int in _NIVEIS_ASSISTENTE:
        letra_assistente = _NIVEIS_ASSISTENTE[cargo_id_int]
        cargo_formatado = f'Professor Assistente, Nível "{letra_assistente}"'
        eh_assistente = True
    else:
        match_assistente = _RE_ASSISTENTE.search(texto)
        match_classe = _RE_CLASSE_NOME.match(texto)
        if match_assistente:
            cargo_formatado = f'Professor Assistente, Nível "{match_assistente.group(1).upper()}"'
            eh_assistente = True
        elif match_classe:
            cargo_formatado = f"Professor, Classe {match_classe.group(1).upper()}"
            eh_professor_classe = True
        elif "PROFESSOR" in cargo_upper and "-" in texto:
            cargo_formatado = re.sub(r"\s*-\s*", ", Classe ", texto, count=1)
            eh_professor_classe = True
        else:
            cargo_formatado = texto

    cargo_formatado = re.sub(r",\s*$", "", cargo_formatado)
    letra = _letra_nivel_referencia(nivel_salarial)
    if not letra:
        return cargo_formatado

    rotulo = _rotulo_letra_salario(cargo_upper, letra, eh_professor_classe, eh_assistente)
    return f"{cargo_formatado}, {rotulo}"


def remover_paragrafo_funcao(html_template: str) -> str:
    """Tira a linha Função do endereçamento quando a modulação não tem função."""
    return _PARAGRAFO_FUNCAO_RE.sub("", html_template)
