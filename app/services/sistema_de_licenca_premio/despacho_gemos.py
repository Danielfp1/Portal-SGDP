"""Montagem do HTML do despacho GEMOS a partir dos templates em Z:."""

from __future__ import annotations

import html
import os
from typing import Any

from requests import RequestException

from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_dados_do_servidor_service,
    detalhar_documentos_processo_lp_service,
    estado_relatorio_de_modulacao_bff_service,
    get_link_documento_lp_service,
    link_documento_despacho_gemos_bff_service,
)
from app.services.sistema_de_licenca_premio.utils import mascarar_cpf_sigla

DIR_TEMPLATES_SEI = (
    r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"
)

MODELO_DESPACHO_GEMOS_GERA_CONTRATO = "gera_contrato"
MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO = "nao_gera_contrato"

ARQUIVOS_TEMPLATE_DESPACHO_GEMOS = {
    MODELO_DESPACHO_GEMOS_GERA_CONTRATO: "despacho_gemos_gera_contrato.html",
    MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO: "despacho_gemos_nao_gera_contrato.html",
}

MARKER_ENDERECAMENTO = "<!-- Endereçamento-assunto -->"
MARKER_CORPO = "<!-- Corpo do Texto -->"
PLACEHOLDER_MANIFESTACAO_CRE = "<INSERIR_MANIFESTAÇÃO>"
PLACEHOLDER_QTD_AULAS = "<INSERIR_QTD_AULAS>"
CHAVES_HTML_DESPACHO_GEMOS = frozenset({"evento_anexo_gemos", "evento_cre"})

_NOMES_SECOES_EDITAVEIS = ("Endereçamento-assunto", "Corpo do Texto")
_NOMES_SECOES_VAZIAS = (
    "Data do Documento",
    "Nome e cargo/função do servidor",
)


class MontagemDespachoGemosError(Exception):
    """Falha de template ou de dados do servidor ao montar o despacho GEMOS."""


def modelo_despacho_gemos_valido(modelo: str) -> bool:
    """True se o id for um dos dois despachos GEMOS."""
    escolhido = str(modelo or "").strip()
    return escolhido in ARQUIVOS_TEMPLATE_DESPACHO_GEMOS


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


def _caminho_template(modelo: str) -> str:
    arquivo = ARQUIVOS_TEMPLATE_DESPACHO_GEMOS.get(modelo)
    if not arquivo:
        raise MontagemDespachoGemosError("Selecione o modelo do despacho.")
    return os.path.join(DIR_TEMPLATES_SEI, arquivo)


def _separar_secoes_template(conteudo: str) -> tuple[str, str]:
    if MARKER_CORPO not in conteudo:
        raise MontagemDespachoGemosError(
            "Seção 'Corpo do Texto' não encontrada no template do despacho GEMOS."
        )
    antes_corpo, corpo = conteudo.split(MARKER_CORPO, 1)
    enderecamento = antes_corpo
    if MARKER_ENDERECAMENTO in enderecamento:
        enderecamento = enderecamento.split(MARKER_ENDERECAMENTO, 1)[1]
    return enderecamento.strip(), corpo.strip()


def _ler_template(modelo: str) -> tuple[str, str]:
    caminho = _caminho_template(modelo)
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            template = arquivo.read()
    except FileNotFoundError as error:
        raise MontagemDespachoGemosError(
            "Template do despacho GEMOS não encontrado em Z:. "
            f"Verifique o arquivo {os.path.basename(caminho)}."
        ) from error
    except OSError as error:
        raise MontagemDespachoGemosError(
            f"Não foi possível ler o template do despacho GEMOS: {error}"
        ) from error
    return _separar_secoes_template(template)


def _texto(valor: Any) -> str:
    if valor is None:
        return ""
    return str(valor).strip()


def _nome_cre_curto(cre: str | None) -> str:
    texto = _texto(cre) or "-"
    if "centralizada" in texto.casefold():
        return "Centralizada"
    upper = texto.upper()
    if upper.startswith("CRE-") or upper.startswith("CRE "):
        return texto[4:].strip() or texto
    return texto


def _jurisdicao_cre(cre: str | None) -> str:
    """Nome curto da CRE, com o prefixo da Coordenação quando ainda não estiver no texto."""
    curto = _nome_cre_curto(cre)
    if curto.casefold() == "centralizada":
        return "Centralizada"
    if curto.casefold().startswith("coordenação"):
        return curto
    return f"Coordenação Regional de Educação de {curto}"


def _valor_token(chave: str, valor: str) -> str:
    if chave in CHAVES_HTML_DESPACHO_GEMOS:
        return valor
    return html.escape(valor, quote=True)


def _substituir_tokens(html_template: str, valores: dict[str, str]) -> str:
    saida = html_template
    for chave in sorted(valores, key=len, reverse=True):
        saida = saida.replace(f"@{chave}@", _valor_token(chave, valores[chave]))
    return saida


def _aplicar_placeholder(
    html_template: str,
    placeholder: str,
    valor: str | None,
) -> str:
    """
    Troca o placeholder pelo valor.
    Sem valor, o placeholder fica escapado para o contenteditable não tratar como tag.
    """
    texto = _texto(valor)
    if texto:
        return html_template.replace(placeholder, html.escape(texto, quote=True))
    return html_template.replace(placeholder, html.escape(placeholder, quote=True))


def _aplicar_manifestacao_cre(html_template: str, manifestacao_cre: str | None) -> str:
    """Troca <INSERIR_MANIFESTAÇÃO> pelo texto opcional."""
    texto = " ".join(_texto(manifestacao_cre).split())
    return _aplicar_placeholder(html_template, PLACEHOLDER_MANIFESTACAO_CRE, texto or None)


def _aplicar_qtd_aulas(html_template: str, qtd_aulas: str | None) -> str:
    """Troca <INSERIR_QTD_AULAS> pelo inteiro; sem número, o placeholder permanece."""
    return _aplicar_placeholder(html_template, PLACEHOLDER_QTD_AULAS, qtd_aulas)


def _dados_servidor(vinculo_id: int | str) -> dict[str, Any]:
    try:
        resposta = buscar_dados_do_servidor_service(vinculo_id)
    except (OSError, RequestException, RuntimeError, ValueError) as error:
        raise MontagemDespachoGemosError(
            "Não foi possível obter os dados do servidor para montar o despacho."
        ) from error
    dados = resposta.get("data") if isinstance(resposta, dict) else None
    if not isinstance(dados, dict):
        raise MontagemDespachoGemosError(
            "Não foi possível obter os dados do servidor para montar o despacho."
        )
    if not _texto(dados.get("nome")):
        raise MontagemDespachoGemosError(
            "Nome do servidor não encontrado para montar o despacho."
        )
    if not mascarar_cpf_sigla(dados.get("cpf")):
        raise MontagemDespachoGemosError(
            "CPF do servidor não encontrado para montar o despacho."
        )
    return dados


def _inteiro_aulas(valor: Any) -> str | None:
    if isinstance(valor, bool) or valor is None or valor == "":
        return None
    try:
        numero = float(valor)
        inteiro = int(numero)
    except (TypeError, ValueError, OverflowError):
        return None
    if numero != inteiro:
        return None
    return str(inteiro)


def _numero_anexo(processo: str, vinculo_id: int) -> str:
    try:
        estado = estado_relatorio_de_modulacao_bff_service(processo, vinculo_id)
    except (OSError, RequestException, RuntimeError, ValueError):
        return ""
    if not isinstance(estado, dict) or estado.get("status") != "success":
        return ""
    eventos = estado.get("eventos")
    if not isinstance(eventos, list):
        return ""
    for item in eventos:
        if not isinstance(item, dict):
            continue
        if str(item.get("chave") or "") != "evento_anexo_gemos":
            continue
        return _texto(item.get("numero"))
    return ""


def _link_documento_gravado(processo: str, vinculo_id: int, numero: str) -> str:
    """LinkAcesso de evento já em eventos_json (ex.: anexo GEMOS)."""
    try:
        resultado = link_documento_despacho_gemos_bff_service(
            processo=processo,
            vinculo_id=vinculo_id,
            protocolo_documento=numero,
        )
    except (OSError, RequestException, RuntimeError, ValueError):
        return ""
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        return ""
    return _texto(resultado.get("link"))


def _link_documento_sei(numero: str) -> str:
    """LinkAcesso de qualquer protocolo no SEI (ex.: documento da CRE/Unidade)."""
    try:
        resultado = get_link_documento_lp_service(numero)
    except (OSError, RequestException, RuntimeError, ValueError):
        return ""
    if isinstance(resultado, tuple):
        resultado = resultado[0] if resultado else {}
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        return ""
    return _texto(resultado.get("link"))


def _html_evento_anexo(numero: str, link: str) -> str:
    """Âncora com LinkAcesso, ou o número escapado quando o link não responde."""
    numero_seguro = html.escape(numero, quote=True)
    if not link:
        return numero_seguro
    href = html.escape(link, quote=True)
    return (
        f'<a href="{href}" style="text-decoration: underline;" '
        f'target="_blank" rel="noopener noreferrer">{numero_seguro}</a>'
    )


def _nome_serie_documento_cre(processo: str, protocolo: str) -> str:
    """Nome da série no SEI do documento da CRE/Unidade; erro se o SEI não devolver o item."""
    try:
        resultado = detalhar_documentos_processo_lp_service(processo, [protocolo])
    except (OSError, RequestException, RuntimeError, ValueError) as error:
        raise MontagemDespachoGemosError(
            "Não foi possível obter o documento da CRE/Unidade no SEI."
        ) from error
    if isinstance(resultado, tuple):
        resultado = resultado[0] if resultado else {}
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        mensagem = ""
        if isinstance(resultado, dict):
            mensagem = _texto(resultado.get("message"))
        raise MontagemDespachoGemosError(
            mensagem or "Não foi possível obter o documento da CRE/Unidade no SEI."
        )
    itens = resultado.get("documentos")
    if not isinstance(itens, list) or not itens:
        raise MontagemDespachoGemosError(
            "Documento da CRE/Unidade não encontrado neste processo."
        )
    item = itens[0] if isinstance(itens[0], dict) else {}
    nome = _texto(item.get("nome"))
    if not nome:
        raise MontagemDespachoGemosError(
            "Nome da série do documento da CRE/Unidade não encontrado no SEI."
        )
    return nome


def _codigo_funcao(valor: Any) -> str:
    """Funcao.id com zero à esquerda em 3 dígitos (ex.: 027). Vazio se ausente."""
    if isinstance(valor, bool) or valor is None or valor == "":
        return ""
    texto = _texto(valor)
    if not texto:
        return ""
    try:
        return f"{int(texto):03d}"
    except (TypeError, ValueError):
        return texto


def _valores_despacho(
    dados: dict[str, Any],
    processo: str,
    vinculo_id: int,
    documento_cre: str,
    documento_cre_nome: str | None = None,
    documento_cre_link: str | None = None,
) -> dict[str, str]:
    nome_cre = _texto(documento_cre_nome)
    if not nome_cre:
        nome_cre = _nome_serie_documento_cre(processo, documento_cre)
    link_cre = _texto(documento_cre_link)
    if not link_cre:
        link_cre = _link_documento_sei(documento_cre)
    valores = {
        "nome_servidor": _texto(dados.get("nome")),
        "cpf": mascarar_cpf_sigla(dados.get("cpf")),
        "cargo": _texto(dados.get("cargo_atual")),
        "lotacao": _texto(dados.get("lotacao")),
        "jurisdicao_cre": _jurisdicao_cre(dados.get("cre")),
        "funcao": _texto(dados.get("funcao")),
        "codigo_funcao": _codigo_funcao(dados.get("codigo_funcao")),
        "documento_cre": nome_cre,
        "evento_cre": _html_evento_anexo(documento_cre, link_cre),
    }
    numero_anexo = _numero_anexo(processo, vinculo_id)
    if numero_anexo:
        valores["evento_anexo_gemos"] = _html_evento_anexo(
            numero_anexo,
            _link_documento_gravado(processo, vinculo_id, numero_anexo),
        )
    return valores


def montar_conteudo_secoes_despacho_gemos(
    vinculo_id: int | str,
    processo: str,
    modelo: str,
    documento_cre: str | None = None,
    documento_cre_nome: str | None = None,
    documento_cre_link: str | None = None,
    qtd_aulas: Any = None,
    manifestacao_cre: str | None = None,
) -> list[dict[str, str]]:
    """
    Lê o template em Z: pelo modelo do select e devolve as quatro seções.
    gera_contrato usa o HTML das aulas; nao_gera_contrato, o da função.
    Exige documento_cre (número SEI).
    documento_cre_nome e documento_cre_link (opcionais) evitam consultar o SEI
    de novo quando o front já os obteve no validar_evento_documento.
    manifestacao_cre (opcional) troca <INSERIR_MANIFESTAÇÃO>; sem texto, o
    placeholder permanece.
    <INSERIR_QTD_AULAS> entra só em gera_contrato, com o inteiro já obtido no
    browser (inclusive 0). Sem número, o placeholder permanece.
    @evento_anexo_gemos@ fica literal quando a origem falha.
    """
    modelo_escolhido = str(modelo or "").strip()
    if not modelo_despacho_gemos_valido(modelo_escolhido):
        raise MontagemDespachoGemosError("Selecione o modelo do despacho.")
    processo_txt = _texto(processo)
    if not processo_txt:
        raise MontagemDespachoGemosError("Processo não informado para montar o despacho.")
    numero_cre = _texto(documento_cre)
    if not numero_cre:
        raise MontagemDespachoGemosError("Selecione o documento da CRE/Unidade.")

    dados = _dados_servidor(vinculo_id)
    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError) as error:
        raise MontagemDespachoGemosError("Vínculo inválido.") from error

    enderecamento, corpo = _ler_template(modelo_escolhido)
    aulas = None
    if modelo_escolhido == MODELO_DESPACHO_GEMOS_GERA_CONTRATO:
        aulas = _inteiro_aulas(qtd_aulas)

    valores = _valores_despacho(
        dados,
        processo_txt,
        vinculo_id_int,
        numero_cre,
        documento_cre_nome=documento_cre_nome,
        documento_cre_link=documento_cre_link,
    )
    enderecamento = _aplicar_qtd_aulas(
        _aplicar_manifestacao_cre(
            _substituir_tokens(enderecamento, valores),
            manifestacao_cre,
        ),
        aulas,
    )
    corpo = _aplicar_qtd_aulas(
        _aplicar_manifestacao_cre(
            _substituir_tokens(corpo, valores),
            manifestacao_cre,
        ),
        aulas,
    )
    return [
        {"Nome": "Endereçamento-assunto", "Conteudo": enderecamento},
        {"Nome": "Corpo do Texto", "Conteudo": corpo},
        {"Nome": "Data do Documento", "Conteudo": ""},
        {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""},
    ]
