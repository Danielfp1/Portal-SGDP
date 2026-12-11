"""Utilitarios para o modulo sistema_de_licenca_premio."""

from __future__ import annotations

from datetime import date

from flask import jsonify, session

SISTEMA_LP = "Sistema de Licença Prêmio"
NIVEL_DESENVOLVEDOR_LP = 11
USUARIO_LP_ANALISTA_SUPLIC = 2
USUARIO_LP_ATRIBUIDOR_SUPLIC = 3
USUARIO_LP_CORSET = 5
USUARIO_LP_GEVAN = 6
USUARIO_LP_GEFOP = 7
USUARIO_LP_GEMOS = 8
USUARIO_LP_ANALISTA_FINAL = 9
USUARIO_LP_SGDP = 10
LP_LIBERADO_PARA_UNIDADES = True
USUARIOS_DEBUG_LP_IDS = frozenset({124, 15, 185})
PROCESSO_DEBUG_LP = "202500006057372"
PROCESSOS_DEBUG_LP = (
    "202500006057372",
    "202400006072677",
    "202600006083562",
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


def rotulo_data_publicacao_aposentadoria(valor: object, hoje: date | None = None) -> str:
    """
    Rótulo da data de publicação da aposentadoria na ficha e no PDF.

    Data posterior a hoje continua previsão. Hoje e o passado são publicação.
    """
    texto = str(valor or "").strip()[:10]
    referencia = hoje or date.today()
    if len(texto) == 10 and texto[4] == "-" and texto[7] == "-" and texto > referencia.isoformat():
        return "Data Previsão Aposentadoria"
    return "Data Publicação Aposentadoria"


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
        if acesso.get("nivel_acesso", 0) >= NIVEL_DESENVOLVEDOR_LP:
            return True

    return False


def e_usuario_debug_lp() -> bool:
    """True se o usuario logado esta na allowlist fixa do sandbox LP."""
    try:
        return int(session.get("usuario", {}).get("id")) in USUARIOS_DEBUG_LP_IDS
    except (TypeError, ValueError):
        return False


def pode_usar_debug_sandbox_lp() -> bool:
    """
    True se o usuario pode ver/usar o sandbox LP.

    Allowlist fixa, Desenvolvedor (11), ou sticky de sessao apos ter sido
    liberado (trocar o perfil no sandbox nao remove o acesso na mesma sessao).
    """
    if e_usuario_debug_lp():
        session["lp_sandbox_liberado"] = True
        return True
    if session.get("lp_sandbox_liberado"):
        return True
    if possui_acesso_desenvolvedor_lp():
        session["lp_sandbox_liberado"] = True
        return True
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


def acesso_consulta_processo_lp() -> bool:
    """Consulta de Processo: 11, ou qualquer papel LP exceto GEFOP (7)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_ANALISTA_SUPLIC,
        USUARIO_LP_ATRIBUIDOR_SUPLIC,
        USUARIO_LP_CORSET,
        USUARIO_LP_GEVAN,
        USUARIO_LP_GEMOS,
        USUARIO_LP_ANALISTA_FINAL,
        USUARIO_LP_SGDP,
    )


def acesso_processos_atribuidos_a_mim_lp() -> bool:
    """Processos Atribuídos a Mim: 11, ou SUPLIC (2/3), GEVAN (6) e GEMOS (8)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_ANALISTA_SUPLIC,
        USUARIO_LP_ATRIBUIDOR_SUPLIC,
        USUARIO_LP_GEVAN,
        USUARIO_LP_GEMOS,
    )


def acesso_acoes_gemos_lp() -> bool:
    """Página, emitir e enviar do relatório: Desenvolvedor (11) ou GEMOS (8), sem a flag."""
    try:
        nivel = int(session.get("nivel_acesso_atual", {}).get("id"))
    except (TypeError, ValueError):
        return False
    return nivel in (NIVEL_DESENVOLVEDOR_LP, USUARIO_LP_GEMOS)


def _nivel_lp_sessao() -> int | None:
    try:
        return int(session.get("nivel_acesso_atual", {}).get("id"))
    except (TypeError, ValueError):
        return None


def acesso_analise_final_lp() -> bool:
    """Visualizar fila/PDF: Desenvolvedor (11), Analista Final (9) ou SGDP (10)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_ANALISTA_FINAL,
        USUARIO_LP_SGDP,
    )


def acesso_card_ocorrencia_gevan_lp() -> bool:
    """Card Cadastrar Ocorrência GEVAN: 2, 3, 5, 6, 8, 9, 10 e Desenvolvedor (11)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_ANALISTA_SUPLIC,
        USUARIO_LP_ATRIBUIDOR_SUPLIC,
        USUARIO_LP_CORSET,
        USUARIO_LP_GEVAN,
        USUARIO_LP_GEMOS,
        USUARIO_LP_ANALISTA_FINAL,
        USUARIO_LP_SGDP,
    )


def acesso_card_ocorrencia_gefop_lp() -> bool:
    """Card Cadastrar Ocorrência GEFOP: GEFOP (7) e Desenvolvedor (11)."""
    return acesso_exclusivo_lp(USUARIO_LP_GEFOP)


def acesso_card_lancar_comunicar_lp() -> bool:
    """Card Lançar e Comunicar: GEFOP (7), SGDP (10) e Desenvolvedor (11)."""
    return acesso_exclusivo_lp(
        USUARIO_LP_GEFOP,
        USUARIO_LP_SGDP,
    )


def acesso_despachos_concessorios_lp() -> bool:
    """Despachos Concessórios: Analista Final (9) e Desenvolvedor (11). SGDP (10) não entra."""
    return acesso_exclusivo_lp(USUARIO_LP_ANALISTA_FINAL)


def mensagem_negacao_despachos_concessorios_lp() -> str:
    return "O usuário não possui permissão para os despachos concessórios."


def pode_registrar_parecer_analise_final_lp() -> bool:
    """Favorável / Desfavorável: papel atual Analista Final (9) ou Desenvolvedor (11)."""
    return _nivel_lp_sessao() in (USUARIO_LP_ANALISTA_FINAL, NIVEL_DESENVOLVEDOR_LP)


def mensagem_negacao_analise_final_lp() -> str:
    return "O usuário não possui permissão para a Análise Final."


def resposta_acesso_negado_pdf():
    return jsonify({"status": "error", "message": "Acesso negado."}), 403
