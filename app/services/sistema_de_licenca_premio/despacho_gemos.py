"""Modelos do despacho GEMOS. O texto oficial ainda não existe."""

from __future__ import annotations

from typing import Any

MODELO_DESPACHO_GEMOS_GERA_CONTRATO = "gera_contrato"
MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO = "nao_gera_contrato"

_NOMES_SECOES_EDITAVEIS = ("Endereçamento-assunto", "Corpo do Texto")
_NOMES_SECOES_VAZIAS = (
    "Data do Documento",
    "Nome e cargo/função do servidor",
)


def modelo_despacho_gemos_valido(modelo: str) -> bool:
    """True se o id for um dos dois despachos GEMOS."""
    escolhido = str(modelo or "").strip()
    return escolhido in (
        MODELO_DESPACHO_GEMOS_GERA_CONTRATO,
        MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO,
    )


def normalizar_conteudo_secoes_gemos(payload: Any) -> list[dict[str, str]] | None:
    """
    Quatro seções no formato do SEI. Endereçamento e Corpo aceitam vazio.
    As duas últimas saem sempre sem conteúdo.
    None se faltar a lista ou um dos dois nomes editáveis.
    """
    if not isinstance(payload, list) or not payload:
        return None

    por_nome: dict[str, str] = {}
    for item in payload:
        if not isinstance(item, dict):
            return None
        nome = str(item.get("Nome") or "").strip()
        if not nome:
            return None
        conteudo = item.get("Conteudo")
        por_nome[nome] = "" if conteudo is None else str(conteudo)

    if any(nome not in por_nome for nome in _NOMES_SECOES_EDITAVEIS):
        return None

    secoes = [
        {"Nome": nome, "Conteudo": por_nome[nome]}
        for nome in _NOMES_SECOES_EDITAVEIS
    ]
    secoes.extend(
        {"Nome": nome, "Conteudo": ""}
        for nome in _NOMES_SECOES_VAZIAS
    )
    return secoes
