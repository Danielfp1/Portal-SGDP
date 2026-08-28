"""Utilitarios para o modulo sistema_de_licenca_premio."""

from __future__ import annotations

from flask import jsonify, session

_PARTICULAS_NOME_PROPRIO = frozenset({"de", "da", "do", "dos", "das", "e"})
SISTEMA_LP = "Sistema de Licença Prêmio"
NIVEL_DESENVOLVEDOR_LP = 11


def formatar_nome_proprio(nome: str) -> str:
    """
    Formata nome em title case, mantendo partículas minúsculas no meio do nome.
    """
    texto = str(nome or "").strip()
    if not texto:
        return ""

    palavras_formatadas: list[str] = []
    for indice, palavra in enumerate(texto.split()):
        palavra_minuscula = palavra.lower()
        if indice > 0 and palavra_minuscula in _PARTICULAS_NOME_PROPRIO:
            palavras_formatadas.append(palavra_minuscula)
            continue

        palavras_formatadas.append(
            palavra_minuscula[0].upper() + palavra_minuscula[1:]
            if palavra_minuscula
            else palavra_minuscula
        )

    return " ".join(palavras_formatadas)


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


def mascarar_cpf_sigla(valor: object) -> str:
    """Formata apenas dígitos da Sigla (CPF no SEI) como 000.000.000-00, com zeros à esquerda."""
    digits = "".join(c for c in str(valor or "") if c.isdigit())
    if not digits:
        return ""
    if len(digits) > 11:
        digits = digits[-11:]
    digits = digits.zfill(11)
    return f"{digits[0:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:11]}"


def possui_acesso_desenvolvedor_lp() -> bool:
    """
    Retorna True se o usuario logado tem nivel Desenvolvedor no LP.

    Usado nas rotas de PDF (fetch) para nao reexecutar ``acesso_requerido`` a cada preview.
    """
    nivel_sessao = session.get("nivel_acesso_atual", {}).get("id")
    if nivel_sessao is not None and nivel_sessao >= NIVEL_DESENVOLVEDOR_LP:
        return True

    for acesso in session.get("acessos", []):
        if acesso.get("sistema", {}).get("nome") != SISTEMA_LP:
            continue
        if acesso.get("nivel_acesso", {}).get("nivel", 0) >= NIVEL_DESENVOLVEDOR_LP:
            return True

    return False


def resposta_acesso_negado_pdf():
    return jsonify({"status": "error", "message": "Acesso negado."}), 403
