"""Montagem do HTML do Despacho SUPLIC (Licença Prêmio) a partir do template em Z:."""

from __future__ import annotations

from typing import Any

from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_dados_do_servidor_service,
)
from app.services.sistema_de_licenca_premio.utils import mascarar_cpf_sigla

TEMPLATE_DESPACHO_SUPLIC = (
    r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"
    r"\despacho_suplic_licenca_premio.html"
)
MARKER_ENDERECAMENTO = "<!-- Endereçamento-assunto -->"
MARKER_CORPO = "<!-- Corpo do Texto -->"
ASSUNTO_FIXO = "Licença-prêmio"


class MontagemDespachoSuplicError(Exception):
    """Erro ao montar seções HTML do despacho SUPLIC."""


def _separar_secoes_template(conteudo: str) -> tuple[str, str]:
    if MARKER_CORPO not in conteudo:
        raise MontagemDespachoSuplicError(
            "Seção 'Corpo do Texto' não encontrada no template do despacho SUPLIC."
        )

    antes_corpo, corpo = conteudo.split(MARKER_CORPO, 1)
    enderecamento = antes_corpo
    if MARKER_ENDERECAMENTO in enderecamento:
        enderecamento = enderecamento.split(MARKER_ENDERECAMENTO, 1)[1]

    return enderecamento.strip(), corpo.strip()


def _extrair_cargo_curto(cargo_atual: str | None) -> str:
    if not cargo_atual:
        return "-"
    return cargo_atual.split(" - ", 1)[0].strip() or "-"


def _substituir_placeholders_despacho(
    html: str,
    *,
    cpf_formatado: str,
    cargo: str,
    lotacao: str,
    nome_servidor: str,
    nome_analista: str,
) -> str:
    return (
        html.replace("@cpf@", cpf_formatado)
        .replace("@cargo@", cargo)
        .replace("@lotacao@", lotacao)
        .replace("@assunto@", ASSUNTO_FIXO)
        .replace("@nome_interessado@", nome_servidor)
        .replace("@nome_servidor@", nome_servidor)
        .replace("@nome_analista@", nome_analista)
    )


def montar_conteudo_secoes_despacho_suplic(
    vinculo_id: int | str,
    nome_analista: str | None = None,
) -> list[dict[str, Any]]:
    """
    Lê o template em Z:, substitui placeholders e retorna ConteudoSecoes para a API LP.
    """
    resposta = buscar_dados_do_servidor_service(vinculo_id)
    dados = resposta.get("data") or {}

    try:
        with open(TEMPLATE_DESPACHO_SUPLIC, encoding="utf-8") as arquivo:
            template = arquivo.read()
    except FileNotFoundError as error:
        raise MontagemDespachoSuplicError(
            "Template do despacho SUPLIC não encontrado em Z:. "
            "Verifique o caminho templates-sei/despacho_suplic_licenca_premio.html."
        ) from error
    except OSError as error:
        raise MontagemDespachoSuplicError(
            f"Não foi possível ler o template do despacho SUPLIC: {error}"
        ) from error

    enderecamento, corpo = _separar_secoes_template(template)

    cpf_formatado = mascarar_cpf_sigla(dados.get("cpf"))
    if not cpf_formatado:
        raise MontagemDespachoSuplicError("CPF do servidor não encontrado para montar o despacho.")

    nome_servidor = str(dados.get("nome") or "").strip()
    if not nome_servidor:
        raise MontagemDespachoSuplicError("Nome do servidor não encontrado para montar o despacho.")

    nome_analista_txt = str(nome_analista or "").strip()
    if not nome_analista_txt:
        raise MontagemDespachoSuplicError(
            "Nome do analista logado não encontrado para montar o despacho."
        )

    # @nome_interessado@ / @nome_servidor@ na linha "Interessado(a)" vêm do template da série
    # Despacho no SEI (não do HTML em Z:). A API LP envia Interessados no incluir_documento.
    kwargs_placeholders = {
        "cpf_formatado": cpf_formatado,
        "cargo": _extrair_cargo_curto(dados.get("cargo_atual")),
        "lotacao": str(dados.get("lotacao") or "-"),
        "nome_servidor": nome_servidor,
        "nome_analista": nome_analista_txt,
    }
    enderecamento = _substituir_placeholders_despacho(enderecamento, **kwargs_placeholders)
    corpo = _substituir_placeholders_despacho(corpo, **kwargs_placeholders)

    return [
        {"Nome": "Endereçamento-assunto", "Conteudo": enderecamento},
        {"Nome": "Corpo do Texto", "Conteudo": corpo},
        {"Nome": "Data do Documento", "Conteudo": ""},
        {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""},
    ]


def conteudo_secoes_editado_ou_none(payload_secoes: Any) -> list[dict[str, Any]] | None:
    """
    Se o analista enviou Endereçamento e Corpo preenchidos, devolve as quatro seções.
    Caso contrário None — o BFF monta o template.
    """
    if not isinstance(payload_secoes, list) or not payload_secoes:
        return None

    por_nome: dict[str, str] = {}
    for item in payload_secoes:
        if not isinstance(item, dict):
            continue
        nome = str(item.get("Nome") or "").strip()
        if not nome:
            continue
        por_nome[nome] = str(item.get("Conteudo") or "")

    enderecamento = por_nome.get("Endereçamento-assunto")
    corpo = por_nome.get("Corpo do Texto")
    if enderecamento is None or corpo is None:
        return None
    if not enderecamento.strip() or not corpo.strip():
        return None

    return [
        {"Nome": "Endereçamento-assunto", "Conteudo": enderecamento},
        {"Nome": "Corpo do Texto", "Conteudo": corpo},
        {"Nome": "Data do Documento", "Conteudo": ""},
        {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""},
    ]
