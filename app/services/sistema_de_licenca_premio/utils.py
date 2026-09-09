"""Utilitarios para o modulo sistema_de_licenca_premio."""

from __future__ import annotations

from flask import jsonify, session

SISTEMA_LP = "Sistema de Licença Prêmio"
NIVEL_DESENVOLVEDOR_LP = 11
USUARIOS_DEBUG_LP_IDS = frozenset({124, 15, 185})
PROCESSO_DEBUG_LP = "202500006057372"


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


def e_usuario_debug_lp() -> bool:
    """True se o usuario logado pode ver o atalho de debug LP."""
    try:
        return int(session.get("usuario", {}).get("id")) in USUARIOS_DEBUG_LP_IDS
    except (TypeError, ValueError):
        return False


def resposta_acesso_negado_pdf():
    return jsonify({"status": "error", "message": "Acesso negado."}), 403
