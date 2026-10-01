"""Utilitarios para o modulo sistema_de_licenca_premio."""

from __future__ import annotations

from datetime import date

from flask import jsonify, session
from sqlalchemy import or_

from app.config.db import db
from app.models.base.Modulacao import Modulacao
from app.models.base.Vinculo import Vinculo

SISTEMA_LP = "Sistema de Licença Prêmio"
NIVEL_DESENVOLVEDOR_LP = 11
USUARIO_LP_ANALISTA_SUPLIC = 2
USUARIO_LP_ATRIBUIDOR_SUPLIC = 3
USUARIO_LP_GEMOS = 8
USUARIO_LP_SECRETARIA = 9
LP_LIBERADO_PARA_UNIDADES = False
USUARIOS_DEBUG_LP_IDS = frozenset({124, 15, 185})
PROCESSO_DEBUG_LP = "202500006057372"

# SGDP_FUNCOES.id=359; SGDP_UNIDADES.id=175 (lotacao SGDP) — espelha constantes_lp no sgdp.
FUNCAO_ID_VINCULO_ANALISE_SUPERINTENDENTE_LP = 359
UNIDADE_ID_LOTACAO_SGDP_LP = 175
MENSAGEM_VINCULO_SUPERINTENDENTE_NEGADO = (
    "É necessário vínculo ativo com função de superintendente na lotação SGDP."
)
MENSAGEM_PARECER_DESENVOLVEDOR_NEGADO = (
    "O perfil Desenvolvedor pode apenas visualizar a análise do superintendente."
)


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


def acesso_exclusivo_lp(*niveis_alvo: int) -> bool:
    """
    True se o caller é Desenvolvedor (11) ou, no lançamento, um dos níveis-alvo.

    Papéis LP são exclusivos (igualdade de ID). Preview: só 11.
    """
    try:
        nivel = int(session.get("nivel_acesso_atual", {}).get("id"))
    except (TypeError, ValueError):
        return False

    if nivel == NIVEL_DESENVOLVEDOR_LP:
        return True
    if LP_LIBERADO_PARA_UNIDADES and nivel in niveis_alvo:
        return True
    return False


def acesso_acoes_despacho_suplic_lp() -> bool:
    """Gerar, Assinar e Encaminhar despacho: 11; no lançamento também SUPLIC (2 e 3)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_ANALISTA_SUPLIC,
        USUARIO_LP_ATRIBUIDOR_SUPLIC,
    )


def acesso_acoes_gemos_lp() -> bool:
    """Relatório de modulação: 11; no lançamento também GEMOS (8)."""
    return acesso_exclusivo_lp(USUARIO_LP_GEMOS)


def servidor_logado_tem_vinculo_superintendente_sgdp() -> bool:
    """Modulação vigente com funcao_id e unidade_id da superintendência SGDP."""
    try:
        servidor_id = int(session.get("servidor", {}).get("id"))
    except (TypeError, ValueError):
        return False

    hoje = date.today()
    existe = (
        db.session.query(Modulacao.id)
        .join(Vinculo, Vinculo.id == Modulacao.vinculo_id)
        .filter(
            Vinculo.servidor_id == servidor_id,
            or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= hoje),
            or_(Modulacao.data_fim.is_(None), Modulacao.data_fim > hoje),
            Modulacao.funcao_id == FUNCAO_ID_VINCULO_ANALISE_SUPERINTENDENTE_LP,
            Modulacao.unidade_id == UNIDADE_ID_LOTACAO_SGDP_LP,
        )
        .first()
    )
    return existe is not None


def _nivel_lp_sessao() -> int | None:
    try:
        return int(session.get("nivel_acesso_atual", {}).get("id"))
    except (TypeError, ValueError):
        return None


def acesso_analise_superintendente_lp() -> bool:
    """Visualizar fila/PDF: Desenvolvedor (11) ou vínculo de superintendente na SGDP."""
    if possui_acesso_desenvolvedor_lp() or e_usuario_debug_lp():
        return True
    return servidor_logado_tem_vinculo_superintendente_sgdp()


def pode_registrar_parecer_analise_superintendente_lp() -> bool:
    """Favorável / Desfavorável: quem tem o vínculo de superintendente na SGDP."""
    return servidor_logado_tem_vinculo_superintendente_sgdp()


def mensagem_somente_leitura_analise_superintendente_lp() -> str:
    """Texto do aviso quando Favorável e Desfavorável ficam desabilitados."""
    if _nivel_lp_sessao() == USUARIO_LP_SECRETARIA:
        return MENSAGEM_VINCULO_SUPERINTENDENTE_NEGADO
    return (
        "Você pode apenas visualizar esta análise. "
        "O parecer é registrado pelo superintendente."
    )


def mensagem_negacao_analise_superintendente_lp() -> str:
    if _nivel_lp_sessao() == USUARIO_LP_SECRETARIA:
        return MENSAGEM_VINCULO_SUPERINTENDENTE_NEGADO
    return "O usuário não possui permissão para a análise do superintendente."


def resposta_acesso_negado_pdf():
    return jsonify({"status": "error", "message": "Acesso negado."}), 403
