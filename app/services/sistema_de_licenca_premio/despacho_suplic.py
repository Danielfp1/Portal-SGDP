"""Montagem do HTML do Despacho SUPLIC (Licença Prêmio) a partir dos templates em Z:."""

from __future__ import annotations

import html
import os
import re
from datetime import date, timedelta
from typing import Any

import requests

from app.services.sistema_de_licenca_premio.cargo_ficha import (
    formatar_cargo_ficha,
    remover_paragrafo_funcao,
)
from app.services.sistema_de_licenca_premio.edicao_doe_goias import (
    consultar_data_portaria_doe,
    consultar_numero_edicao_doe,
)
from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_dados_do_servidor_service,
    get_link_documento_lp_service,
    recomendar_template_despacho_lp_bff_service,
    tokens_teor_despacho_lp_bff_service,
    validar_evento_documento_lp_service,
)
from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    contas_texto_perda_objeto,
    fecho_conta_perda_objeto,
    frase_periodos_usufruidos_perda,
    html_lista_discriminacao_perda,
    contas_texto_prorrogacao,
    frase_tempo_servico,
    frases_usufruiu_todas,
    texto_discriminacao_quinquenios,
    html_lista_periodos,
    html_lista_periodos_fruicao,
    html_lista_quinquenios,
    html_lista_quinquenios_pendentes,
    listar_quinquenios_pendentes,
    meses_concessao_extenso,
    palavra_quinquenio,
    texto_ordinais_o,
    trecho_afastamentos_quinquenios,
    trecho_periodos_aquisitivos,
    trecho_quinquenios_interrompidos,
    trecho_referencia_quinquenios,
    trecho_restaram_quinquenios,
)
from app.services.sistema_de_licenca_premio.utils import formatar_data_br, mascarar_cpf_sigla

DIR_TEMPLATES_SEI = (
    r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"
)

ARQUIVOS_TEMPLATE_DESPACHO_SUPLIC = {
    "encaminhamento_gemos_corset": "despacho_suplic_licenca_premio.html",
    "prorrogacao_sem_saldo": "despacho_suplic_prorrogacao_sem_saldo.html",
    "ciencia_sem_direito": "despacho_suplic_ciencia_sem_direito.html",
    "concessorio_professor": "despacho_suplic_concessorio_professor.html",
    "concessorio_administrativo": "despacho_suplic_concessorio_administrativo.html",
    "concessorio_prorrogacao": "despacho_suplic_concessorio_prorrogacao.html",
    "indeferido_professor": "despacho_suplic_indeferido_professor.html",
    "indeferido_administrativo": "despacho_suplic_indeferido_administrativo.html",
    "perda_objeto": "despacho_suplic_perda_objeto.html",
    "perda_objeto_aposentadoria": "despacho_suplic_perda_objeto_aposentadoria.html",
}

MARKER_ENDERECAMENTO = "<!-- Endereçamento-assunto -->"
MARKER_CORPO = "<!-- Corpo do Texto -->"
ASSUNTO_FIXO = "Licença-prêmio"
IDS_INDEFERIDO = frozenset({"indeferido_professor", "indeferido_administrativo"})
IDS_CIENCIA_CRE = frozenset({"prorrogacao_sem_saldo", "ciencia_sem_direito"})
IDS_DESTINO_CRE_COMPLETO = IDS_INDEFERIDO | IDS_CIENCIA_CRE
IDS_CONCESSORIO = frozenset({
    "concessorio_professor",
    "concessorio_administrativo",
    "concessorio_prorrogacao",
})
IDS_CONCESSORIO_TEXTO_NOVO = frozenset({
    "concessorio_professor",
    "concessorio_administrativo",
})
ID_ENCAMINHAMENTO_GEMOS_CORSET = "encaminhamento_gemos_corset"
ID_PERDA_OBJETO = "perda_objeto"
ID_PERDA_OBJETO_APOSENTADORIA = "perda_objeto_aposentadoria"
MENSAGEM_TEOR_PERDA_OBJETO_AUSENTE = (
    "O teor do despacho de perda de objeto ainda não está cadastrado."
)
ARQUIVO_TEOR_PERDA_OBJETO = "despacho_suplic_perda_objeto.html"
ID_CONCESSORIO_PRORROGACAO = "concessorio_prorrogacao"
ID_USUFRUIU_TODAS = "prorrogacao_sem_saldo"
IDS_RECUSADOS_DESPACHO = frozenset({"ciencia_sem_direito", "perda_objeto"})
MENSAGEM_MODELO_DESPACHO_INDISPONIVEL = "Esse modelo de despacho não está disponível."
NOME_GEMOS = "Gerência de Modulação dos Servidores"
STATUS_DESPACHO_CONCESSORIO = 8
MENSAGEM_SEM_RANKING_CONCESSORIO = (
    "Ranking LP não encontrado para o vínculo. "
    "Corrija o vínculo antes de gerar o despacho concessório."
)
TOKENS_HTML_DESPACHO = frozenset({
    "quinquenios",
    "periodos",
    "trecho_interrompidos",
    "identificacao_funcional",
    "frase_lei",
    "frase_gemos",
    "ancora_requerimento",
    "ancora_ficha",
    "frase_destino_cre",
    "ancora_concessorio",
    "ordinal_gozo_curso",
    "qtd_quinquenios",
    "qtd_implementados",
    "trecho_usufruidos",
    "trecho_remanescentes_agora",
    "trecho_meses_estoque",
    "ja_usufruidos",
    "ainda_nao_concedidos",
    "trecho_lei",
    "trecho_remuneracao",
    "interregno_prorrogacao",
    "trecho_meses_prorrogacao",
    "trecho_lastro",
    "trecho_lastro_curto",
    "trecho_saldo_apos",
    "data_requerimento",
    "interregno_gozo_curso",
    "inicio_gozo_curso",
    "data_ficha",
    "trecho_nomeacao",
    "discriminacao_quinquenios",
    "citacao_corset",
    "citacao_gemos",
    "bloco_gemos",
    "bloco_corset",
    "relato_quinquenios",
    "conta_usufruidos",
    "conta_pendente",
    "bloco_aplicacao",
    "aviso_cargo",
    "conclusao",
    "trecho_tempo",
    "trecho_legitimidade",
    "bloco_afastamentos",
    "abertura_lei",
    "trecho_lotacao",
    "trecho_periodos_pedido",
    "bloco_manifestacoes",
    "bloco_juntada",
    "trecho_evento_ficha",
    "doe_numero",
    "doe_data",
    "data_portaria",
    "data_inatividade",
    "frase_momento",
    "paragrafo_oficio",
    "fundamento_legal",
    "conta_implementados",
    "conta_remanescente",
    "processo_aposentadoria",
    "portaria",
    "destino_cre",
})
CHAVES_REVISAO_PRORROGACAO = frozenset({
    "cpf",
    "cargo",
    "funcao",
    "vinculo",
    "cre",
    "lotacao",
    "assunto",
    "nome_servidor",
})
CHAVES_REVISAO_PERDA_OBJETO_APOSENTADORIA = CHAVES_REVISAO_PRORROGACAO | frozenset({
    "nome",
    "fecho_conta_perda",
})
CHAVES_REVISAO_ENCAMINHAMENTO = frozenset({
    "cpf",
    "cargo",
    "funcao",
    "vinculo",
    "cre",
    "lotacao",
    "assunto",
    "nome_servidor",
    "frase_registros",
    "quesito_i",
    "quesito_iv",
})
CHAVES_REVISAO_SISTEMA_DESPACHO = frozenset({
    "cpf",
    "cargo",
    "funcao",
    "vinculo",
    "cre",
    "lotacao",
    "assunto",
    "inicio_gozo",
    "qtd_meses",
    "qtd_meses_extenso",
    "nome_servidor",
    "quinquenios_ordinais",
    "formulado",
    "identificado",
    "prep_servidor",
    "artigo_interessado",
    "prep_interessado",
    "submetido",
    "de_interessado",
    "de_servidor",
    "artigo_servidor",
    "a_servidor",
    "ordinais_o",
    "palavra_quinquenio",
    "trecho_afastamentos",
    "trecho_restaram",
    "trecho_implementacao",
    "trecho_referencia",
    "destino_cre",
    "trecho_intermedio",
    "demanda_contratacao",
})
CLASSE_REVISAO_SISTEMA = "lp-revisao-sistema"
CLASSE_REVISAO_PENDENTE = "lp-revisao-pendente"
_TOKEN_SOBRA_RE = re.compile(r"@([a-z0-9_]+)@", re.IGNORECASE)


class MontagemDespachoSuplicError(Exception):
    """Erro ao montar seções HTML do despacho SUPLIC."""


def teor_despacho_perda_objeto_cadastrado() -> bool:
    """True quando o HTML do despacho de perda de objeto está em Z:."""
    return os.path.isfile(os.path.join(DIR_TEMPLATES_SEI, ARQUIVO_TEOR_PERDA_OBJETO))


def caminho_template_despacho_suplic(template_id: str) -> str:
    arquivo = ARQUIVOS_TEMPLATE_DESPACHO_SUPLIC.get(template_id)
    if not arquivo:
        raise MontagemDespachoSuplicError(
            "Modelo de despacho inválido. Selecione um modelo da lista."
        )
    return os.path.join(DIR_TEMPLATES_SEI, arquivo)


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


def _formatar_cargo_despacho(cargo_atual: str | None, nivel_salarial: Any = None) -> str:
    """Cargo do despacho: o mesmo texto do card da ficha."""
    texto = formatar_cargo_ficha(cargo_atual, nivel_salarial)
    if not texto or texto == "-":
        return "-"
    return texto


def _nome_cre_curto(cre: str | None) -> str:
    texto = str(cre or "").strip() or "-"
    if "centralizada" in texto.casefold():
        return "Centralizada"
    upper = texto.upper()
    if upper.startswith("CRE-"):
        return texto[4:].strip() or texto
    if upper.startswith("CRE "):
        return texto[4:].strip() or texto
    return texto


def _eh_centralizada(cre: str | None) -> bool:
    return _nome_cre_curto(cre).casefold() == "centralizada"


def _frase_unidade_lotacao(lotacao: str | None) -> str:
    """Unidade da modulação. Sem nome, fica só 'unidade de lotação'."""
    nome = str(lotacao or "").strip()
    if not nome or nome == "-":
        return "unidade de lotação"
    return f"unidade de lotação {nome}"


def _destino_cre_encaminhamento(cre: str | None, lotacao: str | None = None) -> str:
    """Destino depois de 'remessa à'. Centralizada cita a unidade de lotação."""
    if _eh_centralizada(cre):
        return _frase_unidade_lotacao(lotacao)
    curto = _nome_cre_curto(cre)
    if not curto or curto == "-":
        return "Coordenação Regional de Educação de jurisdição"
    if curto.casefold().startswith("coordenação regional"):
        return curto
    return f"Coordenação Regional de Educação de {curto}"


def _trecho_intermedio_concessorio(cre: str | None, lotacao: str | None = None) -> str:
    """Trecho depois de 'por intermédio' no parágrafo de regularidade formal."""
    if _eh_centralizada(cre):
        return f"da {_frase_unidade_lotacao(lotacao)}"
    return "da Coordenação Regional de Educação de jurisdição"


def _flexao_pessoa(sexo: Any) -> dict[str, str]:
    """
    Concordância do concessório novo.
    Sem M ou F, usa servidor(a) para o texto sair fechado.
    """
    codigo = str(sexo or "").strip().casefold()
    if codigo in {"f", "feminino"}:
        return {
            "formulado": "formulada",
            "identificado": "identificada",
            "prep_servidor": "pela servidora",
            "artigo_interessado": "a interessada",
            "prep_interessado": "pela interessada",
            "submetido": "submetida",
            "de_interessado": "da interessada",
            "de_servidor": "da servidora",
            "artigo_servidor": "a servidora",
            "a_servidor": "à servidora",
            "a_interessado": "à interessada",
            "lotado": "lotada",
            "nomeado": "nomeada",
            "foi_aposentado": "foi aposentada",
        }
    if codigo in {"m", "masculino"}:
        return {
            "formulado": "formulado",
            "identificado": "identificado",
            "prep_servidor": "pelo servidor",
            "artigo_interessado": "o interessado",
            "prep_interessado": "pelo interessado",
            "submetido": "submetido",
            "de_interessado": "do interessado",
            "de_servidor": "do servidor",
            "artigo_servidor": "o servidor",
            "a_servidor": "ao servidor",
            "a_interessado": "ao interessado",
            "lotado": "lotado",
            "nomeado": "nomeado",
            "foi_aposentado": "foi aposentado",
        }
    return {
        "formulado": "formulado",
        "identificado": "identificado(a)",
        "prep_servidor": "pelo(a) servidor(a)",
        "artigo_interessado": "o(a) interessado(a)",
        "prep_interessado": "pelo(a) interessado(a)",
        "submetido": "submetido(a)",
        "de_interessado": "do(a) interessado(a)",
        "de_servidor": "do(a) servidor(a)",
        "artigo_servidor": "o(a) servidor(a)",
        "a_servidor": "ao(à) servidor(a)",
        "a_interessado": "ao(à) interessado(a)",
        "lotado": "lotado(a)",
        "nomeado": "nomeado(a)",
        "foi_aposentado": "foi aposentado(a)",
    }


def _formatar_nome_cre(
    cre: str | None,
    template_id: str,
    lotacao: str | None = None,
) -> str:
    """
    Complemento de 'à' no indeferido e nas ciências à CRE.
    Centralizada cita a unidade de lotação. Os demais modelos recebem o nome curto.
    """
    if template_id in IDS_DESTINO_CRE_COMPLETO and _eh_centralizada(cre):
        return _frase_unidade_lotacao(lotacao)
    curto = _nome_cre_curto(cre)
    if template_id in IDS_DESTINO_CRE_COMPLETO:
        if curto.casefold().startswith("coordenação regional"):
            return curto
        return f"Coordenação Regional de Educação de {curto}"
    return curto


def _texto_token(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, str):
        return valor.strip()
    return str(valor).strip()


def _corpo_tokens_teor(resposta: Any) -> dict[str, Any]:
    if not isinstance(resposta, dict) or resposta.get("status") != "success":
        mensagem = ""
        if isinstance(resposta, dict):
            mensagem = _texto_token(resposta.get("message"))
        raise MontagemDespachoSuplicError(
            mensagem or "Não foi possível obter os dados para preencher o despacho."
        )
    tokens = resposta.get("tokens")
    if not isinstance(tokens, dict):
        return {}
    return tokens


def _link_acesso_documento(protocolo: str) -> str:
    numero = _texto_token(protocolo)
    if not numero:
        return ""
    try:
        resultado = get_link_documento_lp_service(numero)
    except Exception as error:
        raise MontagemDespachoSuplicError(
            f"Não foi possível obter o link SEI do documento {numero}."
        ) from error
    if isinstance(resultado, tuple):
        resultado = resultado[0] if resultado else {}
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        mensagem = ""
        if isinstance(resultado, dict):
            mensagem = _texto_token(resultado.get("message"))
        raise MontagemDespachoSuplicError(
            mensagem or f"Não foi possível obter o link SEI do documento {numero}."
        )
    link = _texto_token(resultado.get("link"))
    if not link:
        raise MontagemDespachoSuplicError(
            f"Link do documento {numero} não encontrado no SEI."
        )
    return link


def _valor_placeholder_despacho(chave: str, valor: str) -> str:
    if chave in TOKENS_HTML_DESPACHO:
        return valor
    return html.escape(valor, quote=True)


def _span_revisao(texto: str, classe: str) -> str:
    """Escapa o texto e marca a casca de revisão do preview concessório."""
    return f'<span class="{classe}">{html.escape(texto, quote=True)}</span>'


def _rotulo_token_sobra(chave: str) -> str:
    """Colchete legível a partir da chave interna (@chave@ → [chave com espaços])."""
    return f"[{chave.replace('_', ' ')}]"


def _substituir_tokens_sobrantes(html_template: str) -> str:
    """Troca @chave@ restantes por colchete vermelho. String já vazia não entra aqui."""

    def _trocar(match: re.Match[str]) -> str:
        return _span_revisao(_rotulo_token_sobra(match.group(1)), CLASSE_REVISAO_PENDENTE)

    return _TOKEN_SOBRA_RE.sub(_trocar, html_template)


def _valor_placeholder_concessorio(
    chave: str,
    valor: str,
    chaves_revisao: frozenset[str] | None = None,
) -> str:
    """
    No concessório, valor visível ganha a classe azul.
    Endereço de link e número já dentro do <a> ficam só escapados.
    Vazio permanece vazio — inclusive periodos_usufruidos.
    """
    chaves = (
        CHAVES_REVISAO_SISTEMA_DESPACHO
        if chaves_revisao is None
        else chaves_revisao
    )
    if chave in TOKENS_HTML_DESPACHO:
        return valor
    if not valor:
        return ""
    if chave in chaves:
        return _span_revisao(valor, CLASSE_REVISAO_SISTEMA)
    return html.escape(valor, quote=True)


def _qtd_meses_texto(valor: Any) -> str:
    meses = _meses_positivos(valor)
    if meses <= 0:
        return ""
    return str(meses)


def _meses_positivos(valor: Any) -> int:
    try:
        meses = int(valor)
    except (TypeError, ValueError):
        return 0
    if meses <= 0:
        return 0
    return meses


def montar_preview_despacho_concessorio(
    processo: str,
    nome_analista: str | None = None,
    processo_lp_id: Any = None,
) -> tuple[list[dict[str, Any]], str]:
    """
    Gera o HTML do despacho concessório já gravado no processo.

    Não altera banco e não inclui no SEI. Sem ranking, recusa o preview.
    """
    from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
        preparar_despacho_concessorio_lp_bff_service,
    )

    preparo = preparar_despacho_concessorio_lp_bff_service(processo, processo_lp_id)
    if preparo.get("status") != "success":
        raise MontagemDespachoSuplicError(
            str(preparo.get("message") or "Não foi possível preparar o despacho.")
        )
    if preparo.get("estado") == "aviso":
        raise MontagemDespachoSuplicError(
            str(preparo.get("mensagem") or "Informe os dados no Editar antes de ver o despacho.")
        )
    if preparo.get("estado") == "passo1":
        raise MontagemDespachoSuplicError(
            "Informe os números dos documentos antes de visualizar."
        )
    if not preparo.get("tem_ranking") or not str(preparo.get("template_id") or "").strip():
        raise MontagemDespachoSuplicError(
            str(preparo.get("mensagem") or MENSAGEM_SEM_RANKING_CONCESSORIO)
        )
    if not preparo.get("vinculo_id"):
        raise MontagemDespachoSuplicError(
            "Informe o vínculo no Editar antes de ver o despacho."
        )

    template_id = str(preparo.get("template_id") or "").strip()
    secoes = montar_conteudo_secoes_despacho_suplic(
        preparo["vinculo_id"],
        nome_analista=nome_analista,
        template_id=template_id,
        evento_requerimento=str(preparo.get("evento_requerimento") or "").strip() or None,
        evento_ficha=str(preparo.get("evento_ficha_analise") or "").strip() or None,
        evento_concessorio=str(preparo.get("evento_despacho_concessorio") or "").strip() or None,
        processo=processo,
        usar_gozo_do_processo=True,
    )
    return secoes, template_id


def _interpretar_meses_modal(valor: Any) -> tuple[int | None, str | None]:
    """None quando em branco. Zero permanece zero. Inválido devolve a mensagem."""
    if valor in (None, ""):
        return None, None
    if isinstance(valor, bool) or isinstance(valor, float):
        return None, "Meses concedidos inválidos."
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return None, None
        if not texto.isdigit():
            return None, "Meses concedidos inválidos."
        valor = int(texto)
    if not isinstance(valor, int) or valor < 0:
        return None, "Meses concedidos inválidos."
    return valor, None


def resolver_template_preview_despacho(
    dados: dict[str, Any],
) -> tuple[str, str | None, bool, int | None, bool]:
    """
    Devolve template, início do gozo, se o gozo sai do processo, meses do modal
    e se o texto deve usar esses meses em vez da coluna.

    No status 8 vale o modal: zero vira sem período e não volta ao concessório
    recomendado. Fora dele, o template é o do browser, salvo zero gravado
    num concessório, que também vira sem período.
    """
    template_pedido = str(dados.get("template_id") or "").strip()
    if template_pedido in IDS_RECUSADOS_DESPACHO:
        raise MontagemDespachoSuplicError(MENSAGEM_MODELO_DESPACHO_INDISPONIVEL)

    resposta = recomendar_template_despacho_lp_bff_service({
        "processo": str(dados.get("processo") or "").strip(),
        "vinculo_id": dados.get("vinculo_id"),
    })
    sinais = resposta.get("sinais") if isinstance(resposta, dict) else None
    status_id = None
    if isinstance(sinais, dict):
        try:
            status_id = int(sinais.get("status_id"))
        except (TypeError, ValueError):
            status_id = None

    inicio = str(dados.get("inicio_gozo") or "").strip() or None
    sucesso = isinstance(resposta, dict) and resposta.get("status") == "success"
    if sucesso and status_id == STATUS_DESPACHO_CONCESSORIO:
        coluna = resposta.get("qtd_meses_concedido")
        if dados.get("gravar_meses_concedido") is True:
            meses_modal, erro_meses = _interpretar_meses_modal(dados.get("qtd_meses_concedido"))
            if erro_meses:
                raise MontagemDespachoSuplicError(erro_meses)
            zero = meses_modal == 0
        else:
            meses_modal = None
            zero = coluna == 0
        if zero:
            return ID_USUFRUIU_TODAS, inicio, False, None, False
        concessorio = str(resposta.get("template_concessorio") or "").strip()
        if concessorio not in IDS_CONCESSORIO:
            raise MontagemDespachoSuplicError(MENSAGEM_SEM_RANKING_CONCESSORIO)
        return concessorio, inicio, False, meses_modal, True

    if not template_pedido:
        raise MontagemDespachoSuplicError("Selecione o modelo do despacho.")
    if (
        sucesso
        and template_pedido in IDS_CONCESSORIO
        and resposta.get("qtd_meses_concedido") == 0
    ):
        return ID_USUFRUIU_TODAS, inicio, False, None, False
    return template_pedido, inicio, False, None, False


def _meses_do_texto_concessorio(
    tokens: dict[str, Any],
    *,
    meses_modal: int | None,
    priorizar_modal: bool,
) -> Any:
    """
    Meses do teor. O saldo do ranking só entra com a coluna vazia, ou quando
    o modal do status 8 veio em branco.
    """
    if priorizar_modal:
        if meses_modal and meses_modal > 0:
            return meses_modal
        return tokens.get("qtd_meses")
    coluna = tokens.get("qtd_meses_concedido")
    if coluna == 0:
        return 0
    gravados = _meses_positivos(coluna)
    if gravados:
        return gravados
    return tokens.get("qtd_meses")


def _aplicar_gozo_concessorio(
    valores: dict[str, str],
    tokens: dict[str, Any],
    *,
    do_processo: bool,
    inicio_informado: str | None,
    revisao: bool,
    meses_modal: int | None = None,
    priorizar_modal: bool = False,
) -> None:
    """
    Preenche início, meses e períodos do concessório.

    Com dados do processo, chave ausente permanece no HTML para virar colchete vermelho.
    Fora do status 8, meses gravados na ficha substituem o saldo; a data continua a do modal.
    No status 8, data e meses saem do modal. Campo de meses em branco usa o saldo.
    """
    if do_processo:
        inicio_br = formatar_data_br(tokens.get("data_inicial_gozo"))
        meses = _meses_positivos(tokens.get("qtd_meses_concedido"))
        if inicio_br:
            valores["inicio_gozo"] = inicio_br
        if meses:
            valores["qtd_meses"] = str(meses)
        if inicio_br and meses:
            valores["periodos"] = html_lista_periodos(
                tokens.get("data_inicial_gozo"),
                meses,
                revisao_concessorio=revisao,
                quinquenios=tokens.get("quinquenios"),
            )
        return

    valores["inicio_gozo"] = formatar_data_br(inicio_informado)
    meses = _meses_do_texto_concessorio(
        tokens,
        meses_modal=meses_modal,
        priorizar_modal=priorizar_modal,
    )
    valores["qtd_meses"] = _qtd_meses_texto(meses)
    valores["periodos"] = html_lista_periodos(
        inicio_informado,
        meses,
        revisao_concessorio=revisao,
        quinquenios=tokens.get("quinquenios"),
    )


def _substituir_placeholders_despacho(html_template: str, valores: dict[str, str]) -> str:
    saida = html_template
    for chave in sorted(valores, key=len, reverse=True):
        saida = saida.replace(
            f"@{chave}@",
            _valor_placeholder_despacho(chave, valores[chave]),
        )
    return saida


def _substituir_placeholders_concessorio(
    html_template: str,
    valores: dict[str, str],
    *,
    marcar_sobra: bool = True,
    chaves_revisao: frozenset[str] | None = None,
) -> str:
    """Substitui placeholders do concessório. A sobra vira colchete só na prorrogação."""
    saida = html_template
    for chave in sorted(valores, key=len, reverse=True):
        saida = saida.replace(
            f"@{chave}@",
            _valor_placeholder_concessorio(
                chave,
                valores[chave],
                chaves_revisao,
            ),
        )
    if not marcar_sobra:
        return saida
    return _substituir_tokens_sobrantes(saida)


def _texto_presente(valor: str) -> bool:
    texto = str(valor or "").strip()
    return bool(texto) and texto != "-"


def _preencher_concessorio_texto_novo(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
) -> None:
    """
    Listas, gênero e CRE dos concessórios administrativo e professor.
    Dado obrigatório ausente interrompe. Não deixa colchete no HTML.
    """
    if not _texto_presente(valores.get("cargo", "")):
        raise MontagemDespachoSuplicError(
            "Cargo do vínculo não encontrado para montar o despacho."
        )
    if not _texto_presente(valores.get("vinculo", "")):
        raise MontagemDespachoSuplicError(
            "Vínculo não encontrado para montar o despacho."
        )
    if not _texto_presente(valores.get("evento_requerimento", "")):
        raise MontagemDespachoSuplicError(
            "Informe o documento de requerimento antes de gerar o despacho."
        )
    if not _texto_presente(valores.get("inicio_gozo", "")):
        raise MontagemDespachoSuplicError(
            "Informe a data de início do gozo antes de gerar o despacho."
        )
    meses = _meses_positivos(valores.get("qtd_meses"))
    if meses <= 0:
        raise MontagemDespachoSuplicError(
            "Informe a quantidade de meses antes de gerar o despacho."
        )
    pendentes = listar_quinquenios_pendentes(tokens.get("quinquenios"))
    if not pendentes:
        raise MontagemDespachoSuplicError(
            "Não há quinquênio pendente de fruição para montar o despacho."
        )

    ordens = [int(item["ordem"]) for item in pendentes]
    valores["quinquenios"] = html_lista_quinquenios_pendentes(pendentes)
    valores["periodos"] = html_lista_periodos_fruicao(
        valores["inicio_gozo"],
        meses,
        tokens.get("quinquenios"),
    )
    valores["qtd_meses_extenso"] = meses_concessao_extenso(meses)
    valores["ordinais_o"] = texto_ordinais_o(ordens)
    valores["palavra_quinquenio"] = palavra_quinquenio(len(ordens))
    valores["trecho_afastamentos"] = trecho_afastamentos_quinquenios(
        tokens.get("quinquenios")
    )
    valores["trecho_restaram"] = trecho_restaram_quinquenios(len(ordens))
    valores["trecho_implementacao"] = trecho_periodos_aquisitivos(len(ordens))
    valores["trecho_referencia"] = trecho_referencia_quinquenios(ordens)
    valores["destino_cre"] = _destino_cre_encaminhamento(
        dados.get("cre"), dados.get("lotacao"),
    )
    valores["trecho_intermedio"] = _trecho_intermedio_concessorio(
        dados.get("cre"), dados.get("lotacao"),
    )
    valores["demanda_contratacao"] = (
        "demanda contratação temporária"
        if bool(tokens.get("gera_contrato"))
        else "não demanda contratação temporária"
    )
    valores.update(_flexao_pessoa(dados.get("sexo")))


def _eh_professor_lp(tipo_cargo: Any, cargo: Any) -> bool:
    """Mesma regra do concessório: tipo Prof ou a palavra professor no cargo."""
    tipo = str(tipo_cargo or "").strip().casefold()
    if tipo in {"prof", "professor"}:
        return True
    return "professor" in str(cargo or "").casefold()


_LEI_PROFESSOR_PRORROGACAO = (
    "no art. 109 da Lei estadual nº 13.909/2001 e preservada, "
    "quanto aos períodos já adquiridos, pelo art. 3º das Disposições "
    "Transitórias da Lei estadual nº 20.757/2020"
)
_LEI_ADMIN_PRORROGACAO = (
    "no art. 243 da Lei estadual nº 10.460/1988 e preservada, "
    "quanto aos períodos já adquiridos, pelo art. 290 da Lei estadual nº 20.756/2020"
)
_REMUNERACAO_PROFESSOR_PRORROGACAO = (
    "a remuneração média apurada na forma do art. 4º da Portaria nº 0854/2023"
)
_REMUNERACAO_ADMIN_PRORROGACAO = "a remuneração do cargo efetivo"
_ROTULOS_PENDENTES_PRORROGACAO = {
    "ordinal_gozo_curso": "[ordinal do gozo em curso]",
    "qtd_quinquenios": "[quantidade de quinquênios]",
    "qtd_implementados": "[quantidade de quinquênios]",
    "trecho_usufruidos": "[quinquênios usufruídos]",
    "ja_usufruidos": "[quinquênios usufruídos]",
    "ainda_nao_concedidos": "[quinquênios não concedidos]",
    "trecho_remanescentes_agora": "[quinquênios não concedidos]",
    "trecho_meses_estoque": "[meses do estoque]",
    "interregno_prorrogacao": "[interregno da prorrogação]",
    "trecho_meses_prorrogacao": "[meses da prorrogação]",
    "trecho_lastro": "[período de lastro]",
    "trecho_lastro_curto": "[período de lastro]",
    "trecho_saldo_apos": "[saldo após a fruição]",
}
_BLOCO_GEMOS_PRORROGACAO = (
    '<p class="Texto_Justificado_Recuo_Primeira_Linha"><i>'
    '<span class="lp-revisao-pendente">'
    "[Bloco — Despacho da Gerência de Modulação de Servidores, quando houver diligência.]"
    "</span></i></p>"
)
_BLOCO_CORSET_PRORROGACAO = (
    '<p class="Texto_Justificado_Recuo_Primeira_Linha"><i>'
    '<span class="lp-revisao-pendente">'
    "[Bloco — Certidão da Corregedoria Setorial, quando houver diligência.]"
    "</span></i></p>"
)


def _flexao_prorrogacao(sexo: Any) -> dict[str, str]:
    """
    Concordância do concessório de prorrogação.
    Fica na cor do texto. Sem M ou F, a forma com (a).
    """
    base = _flexao_pessoa(sexo)
    codigo = str(sexo or "").strip().casefold()
    if codigo in {"f", "feminino"}:
        extra = {
            "lotado": "lotada",
            "ao_interessado": "à interessada",
            "devera_reassumir": "a interessada deverá reassumir",
            "percebera": "a interessada perceberá",
            "e_titular": "a interessada é titular",
            "nomeado": "nomeada",
        }
    elif codigo in {"m", "masculino"}:
        extra = {
            "lotado": "lotado",
            "ao_interessado": "ao interessado",
            "devera_reassumir": "o interessado deverá reassumir",
            "percebera": "o interessado perceberá",
            "e_titular": "o interessado é titular",
            "nomeado": "nomeado",
        }
    else:
        extra = {
            "lotado": "lotado(a)",
            "ao_interessado": "ao(à) interessado(a)",
            "devera_reassumir": "o(a) interessado(a) deverá reassumir",
            "percebera": "o(a) interessado(a) perceberá",
            "e_titular": "o(a) interessado(a) é titular",
            "nomeado": "nomeado(a)",
        }
    return {**base, **extra}


def _span_classe(miolo_html: str, classe: str) -> str:
    return f'<span class="{classe}">{miolo_html}</span>'


def _azul_ou_pendente(texto: str, rotulo: str) -> str:
    if not texto:
        return _span_revisao(rotulo, CLASSE_REVISAO_PENDENTE)
    return _span_revisao(texto, CLASSE_REVISAO_SISTEMA)


def _frase_destino_prorrogacao(cre: str | None, lotacao: str | None) -> str:
    """Regional em azul. Na Centralizada, o nome da lotação fica em negrito."""
    if _eh_centralizada(cre):
        nome = str(lotacao or "").strip()
        if not nome or nome == "-":
            miolo = "unidade de lotação"
        else:
            miolo = f"unidade de lotação <b>{html.escape(nome, quote=True)}</b>"
        return _span_classe(miolo, CLASSE_REVISAO_SISTEMA)
    return _span_revisao(
        _destino_cre_encaminhamento(cre, lotacao),
        CLASSE_REVISAO_SISTEMA,
    )


def _ancora_ou_pendente(numero: str, link: str, rotulo: str) -> str:
    if not _texto_presente(numero):
        return _span_revisao(rotulo, CLASSE_REVISAO_PENDENTE)
    return _ancora_evento_despacho(numero, link)


def _data_dia_br(valor: Any) -> str:
    """Dia em DD/MM/AAAA. Outro formato volta vazio para o colchete ficar."""
    texto = _texto_token(valor).split(" ")[0].strip()
    if "T" in texto:
        texto = texto.split("T", 1)[0]
    bruto = formatar_data_br(texto)
    if len(bruto) == 10 and bruto[2] == "/" and bruto[5] == "/":
        return bruto
    return ""


def _dia_de_data_hora_geracao(valor: Any) -> str:
    """Só o dia de AndamentoGeracao.DataHora."""
    return _data_dia_br(valor)


def _consultar_geracao_documento(processo: str, protocolo: str) -> tuple[str, str]:
    """
    Dia e link via validar_evento_documento.
    Falha da consulta ou data ausente não interrompem o Visualizar.
    """
    numero = _texto_token(protocolo)
    if not numero or not _texto_token(processo):
        return "", ""
    try:
        resultado = validar_evento_documento_lp_service(processo, numero)
    except requests.RequestException:
        return "", ""
    if not isinstance(resultado, dict) or not resultado.get("valido"):
        return "", ""
    return (
        _dia_de_data_hora_geracao(resultado.get("data_hora_geracao")),
        _texto_token(resultado.get("link")),
    )


def _geracao_citacoes_prorrogacao(
    processo: str,
    *,
    requerimento: str,
    ficha: str,
    corset: str,
    gemos: str,
) -> dict[str, str]:
    """Datas de geração e os links da CORSET e da GEMOS. Data ausente fica vazia."""
    data_requerimento, _link_requerimento = _consultar_geracao_documento(processo, requerimento)
    data_ficha, _link_ficha = _consultar_geracao_documento(processo, ficha)
    data_corset, link_corset = _consultar_geracao_documento(processo, corset)
    data_gemos, link_gemos = _consultar_geracao_documento(processo, gemos)
    return {
        "data_requerimento": data_requerimento,
        "data_ficha": data_ficha,
        "data_corset": data_corset,
        "link_corset": link_corset,
        "data_gemos": data_gemos,
        "link_gemos": link_gemos,
    }


def _numero_evento_revisao(numero: str, link: str) -> str:
    """Âncora azul quando há link. Sem link, o número continua azul e o Visualizar abre."""
    if _texto_presente(link):
        return _ancora_evento_despacho(numero, link)
    return _span_revisao(numero, CLASSE_REVISAO_SISTEMA)


def _trecho_nomeacao_prorrogacao(data_inicio: Any, nomeado: str) -> str:
    """
    O trecho inteiro vai em azul, com a vírgula.
    Sem data de nomeação, sai da frase — inclusive a vírgula que o antecede.
    """
    data = _data_dia_br(data_inicio)
    if not data:
        return ""
    frase = _span_revisao(f"{nomeado} em {data},", CLASSE_REVISAO_SISTEMA)
    return f", {frase}"


def _citacao_corset_prorrogacao(numero: str, data: str, link: str) -> str:
    if not _texto_presente(numero):
        return _span_revisao(
            "[número e data da certidão da CORSET]",
            CLASSE_REVISAO_PENDENTE,
        )
    if data:
        data_html = _span_revisao(data, CLASSE_REVISAO_SISTEMA)
    else:
        data_html = _span_revisao("[data da certidão]", CLASSE_REVISAO_PENDENTE)
    return f"Certidão evento nº {_numero_evento_revisao(numero, link)}, de {data_html}"


def _citacao_gemos_prorrogacao(
    numero: str,
    data: str,
    link: str,
    gera_contrato: bool,
) -> str:
    if not _texto_presente(numero) or gera_contrato:
        return _span_revisao(
            "[número, data e manifestação da GEMOS]",
            CLASSE_REVISAO_PENDENTE,
        )
    if data:
        data_html = _span_revisao(data, CLASSE_REVISAO_SISTEMA)
    else:
        data_html = _span_revisao("[data do despacho]", CLASSE_REVISAO_PENDENTE)
    absorcao = _span_revisao(
        "[descrever a solução de absorção]",
        CLASSE_REVISAO_PENDENTE,
    )
    return (
        "a Gerência de Modulação de Servidores, por meio do Despacho evento nº "
        f"{_numero_evento_revisao(numero, link)}, de {data_html}, apurou que a "
        "extensão pretendida não acarretará a necessidade de contratação temporária, "
        f"{absorcao}"
    )


def _preencher_fatos_prorrogacao(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
    geracao: dict[str, str],
) -> None:
    """Gozo em curso, datas, nomeação, quinquênios, CORSET e GEMOS."""
    inicio_gozo = _data_dia_br(tokens.get("gozo_em_curso_inicio"))
    fim_gozo = _data_dia_br(tokens.get("gozo_em_curso_fim"))
    interregno = f"{inicio_gozo} a {fim_gozo}" if inicio_gozo and fim_gozo else ""
    valores["interregno_gozo_curso"] = _azul_ou_pendente(
        interregno, "[início e fim do gozo em curso]",
    )
    valores["inicio_gozo_curso"] = _azul_ou_pendente(
        inicio_gozo, "[início do gozo em curso]",
    )
    valores["data_requerimento"] = _azul_ou_pendente(
        _data_dia_br(geracao.get("data_requerimento")),
        "[data do requerimento]",
    )
    valores["data_ficha"] = _azul_ou_pendente(
        _data_dia_br(geracao.get("data_ficha")),
        "[data da ficha]",
    )
    valores["trecho_nomeacao"] = _trecho_nomeacao_prorrogacao(
        dados.get("data_inicio_vinculo"),
        valores.get("nomeado", "nomeado(a)"),
    )
    discriminacao = texto_discriminacao_quinquenios(tokens.get("quinquenios"))
    valores["discriminacao_quinquenios"] = _azul_ou_pendente(
        discriminacao,
        "[discriminar quinquênios, recontagens e fruição]",
    )
    evento_corset = _texto_token(tokens.get("evento_certidao_corset"))
    evento_gemos = _texto_token(tokens.get("evento_despacho_gemos"))
    valores["citacao_corset"] = _citacao_corset_prorrogacao(
        evento_corset,
        _data_dia_br(geracao.get("data_corset")),
        _texto_token(geracao.get("link_corset")),
    )
    valores["citacao_gemos"] = _citacao_gemos_prorrogacao(
        evento_gemos,
        _data_dia_br(geracao.get("data_gemos")),
        _texto_token(geracao.get("link_gemos")),
        bool(tokens.get("gera_contrato")),
    )
    valores["bloco_gemos"] = "" if _texto_presente(evento_gemos) else _BLOCO_GEMOS_PRORROGACAO
    valores["bloco_corset"] = "" if _texto_presente(evento_corset) else _BLOCO_CORSET_PRORROGACAO


def _preencher_concessorio_prorrogacao(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
    geracao: dict[str, str] | None = None,
) -> None:
    """
    Teor do concessório de prorrogação.
    A concordância fica na cor do texto. O fato que falta vira colchete.
    """
    valores.update(_flexao_prorrogacao(dados.get("sexo")))
    professor = _eh_professor_lp(tokens.get("tipo_cargo"), dados.get("cargo_atual"))
    valores["frase_destino_cre"] = _frase_destino_prorrogacao(
        dados.get("cre"), dados.get("lotacao"),
    )
    valores["trecho_lei"] = _span_revisao(
        _LEI_PROFESSOR_PRORROGACAO if professor else _LEI_ADMIN_PRORROGACAO,
        CLASSE_REVISAO_SISTEMA,
    )
    valores["trecho_remuneracao"] = _span_revisao(
        _REMUNERACAO_PROFESSOR_PRORROGACAO if professor else _REMUNERACAO_ADMIN_PRORROGACAO,
        CLASSE_REVISAO_SISTEMA,
    )
    valores["ancora_concessorio"] = _ancora_ou_pendente(
        valores.get("evento_concessorio", ""),
        valores.get("link_acesso_concessorio", ""),
        "[número do evento]",
    )
    contas = contas_texto_prorrogacao(
        tokens.get("quinquenios"),
        tokens.get("qtd_meses"),
        valores.get("inicio_gozo", ""),
        valores.get("qtd_meses", ""),
    )
    for chave, rotulo in _ROTULOS_PENDENTES_PRORROGACAO.items():
        valores[chave] = _azul_ou_pendente(contas.get(chave, ""), rotulo)
    _preencher_fatos_prorrogacao(valores, tokens, dados, geracao or {})


def _flexao_encaminhamento(sexo: Any) -> dict[str, str]:
    """
    Concordância do encaminhamento GEMOS e CORSET.
    A flexão fica na cor do texto. Sem M ou F, permanece a forma com (a).
    """
    base = _flexao_pessoa(sexo)
    codigo = str(sexo or "").strip().casefold()
    if codigo in {"f", "feminino"}:
        extra = {
            "modulado": "modulada",
            "lotado": "lotada",
            "acusado": "acusada",
            "de_requerente": "da requerente",
            "artigo_lei_admin": "à servidora administrativa",
        }
    elif codigo in {"m", "masculino"}:
        extra = {
            "modulado": "modulado",
            "lotado": "lotado",
            "acusado": "acusado",
            "de_requerente": "do requerente",
            "artigo_lei_admin": "ao servidor administrativo",
        }
    else:
        extra = {
            "modulado": "modulado(a)",
            "lotado": "lotado(a)",
            "acusado": "acusado(a)",
            "de_requerente": "do(a) requerente",
            "artigo_lei_admin": "ao(à) servidor(a) administrativo(a)",
        }
    return {**base, **extra}


def _ancora_evento_despacho(numero: str, link: str) -> str:
    """Âncora azul do evento. Sem número, o lugar fica vazio para o analista completar."""
    if not _texto_presente(numero):
        return ""
    href = html.escape(link, quote=True)
    rotulo = html.escape(numero, quote=True)
    return (
        f'<a href="{href}" class="{CLASSE_REVISAO_SISTEMA}" '
        f'target="_blank" rel="noopener noreferrer">{rotulo}</a>'
    )


def _trecho_lotacao_encaminhamento(lotado: str, lotacao: str, cre: str | None) -> str:
    """Oração de lotação e regional. Sem lotação, a oração sai."""
    if not _texto_presente(lotacao):
        return ""
    nome_lotacao = f"<b>{_span_revisao(lotacao, CLASSE_REVISAO_SISTEMA)}</b>"
    if _eh_centralizada(cre):
        return f"{lotado} na unidade de lotação {nome_lotacao}"
    curto = _nome_cre_curto(cre)
    regional = curto if _texto_presente(curto) else "jurisdição"
    nome_regional = _span_revisao(regional, CLASSE_REVISAO_SISTEMA)
    return (
        f"{lotado} em {nome_lotacao}, da Coordenação Regional de Educação de {nome_regional}"
    )


def _identificacao_encaminhamento(
    *,
    professor: bool,
    cargo: str,
    funcao: str,
    lotacao: str,
    cre: str | None,
    flexao: dict[str, str],
) -> str:
    """Frase do cargo, da função e da lotação, com o dado preenchido em azul."""
    partes = [
        "ocupante do cargo efetivo de "
        + _span_revisao(cargo, CLASSE_REVISAO_SISTEMA)
    ]
    if _texto_presente(funcao):
        nome_funcao = _span_revisao(funcao, CLASSE_REVISAO_SISTEMA)
        if professor:
            partes.append(f"{flexao['modulado']} na função {nome_funcao}")
        else:
            partes.append(f"em exercício da função {nome_funcao}")
    lotacao_txt = _trecho_lotacao_encaminhamento(flexao["lotado"], lotacao, cre)
    if lotacao_txt:
        partes.append(lotacao_txt)
    return ", ".join(partes)


def _frases_perfil_encaminhamento(professor: bool, flexao: dict[str, str]) -> dict[str, str]:
    """Lei, manifestação da GEMOS e quesitos (i) e (iv), conforme o perfil."""
    if professor:
        return {
            "frase_lei": _span_revisao(
                "Lei estadual nº 13.909/2001, aplicável ao professor",
                CLASSE_REVISAO_SISTEMA,
            ),
            "frase_gemos": (
                f'<span class="{CLASSE_REVISAO_SISTEMA}">A primeira, a cargo da '
                f"<b>{NOME_GEMOS}</b>, destina-se a apurar a repercussão "
                "do afastamento sobre a regularidade da oferta educacional e a eventual "
                "necessidade de contratação temporária de professor substituto, elemento "
                "que integra o próprio requisito legal relativo à inexistência de déficit."
                "</span>"
            ),
            "frase_registros": "modulação",
            "quesito_i": "com a discriminação de sua carga horária por turno",
            "quesito_iv": (
                "se o afastamento acarretará a necessidade de contratação temporária "
                "de servidor substituto, e por qual período, com indicação da hipótese "
                "legal autorizadora e de eventual impedimento à contratação, inclusive "
                "de ordem eleitoral."
            ),
        }
    return {
        "frase_lei": _span_revisao(
            "Lei estadual nº 10.460/1988, aplicável " + flexao["artigo_lei_admin"],
            CLASSE_REVISAO_SISTEMA,
        ),
        "frase_gemos": (
            f'<span class="{CLASSE_REVISAO_SISTEMA}">A primeira, a cargo da '
            f"<b>{NOME_GEMOS}</b>, destina-se a apurar a continuidade dos "
            "serviços da unidade de lotação, suporte fático indispensável à motivação "
            "do juízo discricionário da Administração.</span>"
        ),
        "frase_registros": "lotação",
        "quesito_i": (
            "com a discriminação das atribuições efetivamente exercidas e do respectivo turno"
        ),
        "quesito_iv": (
            "se o afastamento acarretará comprometimento da continuidade dos serviços, "
            "em que extensão e por qual período."
        ),
    }


def _preencher_encaminhamento_gemos_corset(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
    evento_requerimento: str,
    evento_ficha: str,
) -> None:
    """
    Monta o encaminhamento GEMOS e CORSET.
    Nome, CPF, cargo, vínculo e requerimento ausentes interrompem o visualizar.
    """
    if not _texto_presente(valores.get("cargo", "")):
        raise MontagemDespachoSuplicError(
            "Cargo do vínculo não encontrado para montar o despacho."
        )
    if not _texto_presente(valores.get("vinculo", "")):
        raise MontagemDespachoSuplicError(
            "Vínculo não encontrado para montar o despacho."
        )
    if not _texto_presente(evento_requerimento):
        raise MontagemDespachoSuplicError(
            "Informe o documento de requerimento antes de gerar o despacho."
        )

    flexao = _flexao_encaminhamento(dados.get("sexo"))
    professor = _eh_professor_lp(tokens.get("tipo_cargo"), dados.get("cargo_atual"))
    funcao = str(valores.get("funcao") or "").strip()
    valores.update(flexao)
    valores.update(_frases_perfil_encaminhamento(professor, flexao))
    valores["identificacao_funcional"] = _identificacao_encaminhamento(
        professor=professor,
        cargo=valores["cargo"],
        funcao=funcao,
        lotacao=valores.get("lotacao", ""),
        cre=dados.get("cre"),
        flexao=flexao,
    )
    valores["ancora_requerimento"] = _ancora_evento_despacho(
        evento_requerimento,
        valores.get("link_acesso", ""),
    )
    if _texto_presente(evento_ficha):
        valores["ancora_ficha"] = _ancora_evento_despacho(
            evento_ficha,
            _link_acesso_documento(evento_ficha),
        )
        return
    valores["ancora_ficha"] = ""


def _flexao_usufruiu_todas(sexo: Any) -> dict[str, str]:
    """
    Concordância de quem já usufruiu todas.
    Fica na cor do texto. Sem M ou F, a forma com (a).
    """
    base = _flexao_prorrogacao(sexo)
    codigo = str(sexo or "").strip().casefold()
    if codigo in {"f", "feminino"}:
        extra = {
            "jurisdicionado": "jurisdicionada",
            "cientificado": "Cientificada a servidora",
        }
    elif codigo in {"m", "masculino"}:
        extra = {
            "jurisdicionado": "jurisdicionado",
            "cientificado": "Cientificado o servidor",
        }
    else:
        extra = {
            "jurisdicionado": "jurisdicionado(a)",
            "cientificado": "Cientificado(a) o(a) servidor(a)",
        }
    return {**base, **extra}


def _paragrafo_usufruiu(miolo: str) -> str:
    return f'<p class="Texto_Justificado_Recuo_Primeira_Linha">{miolo}</p>'


def _trecho_nomeacao_usufruiu(data_inicio: Any, nomeado: str) -> str:
    """
    O trecho inteiro vai em azul, com a vírgula e o espaço.
    Sem data, sai da frase e não vira colchete.
    """
    data = _data_dia_br(data_inicio)
    if not data:
        return ""
    return _span_revisao(f"{nomeado} em {data}, ", CLASSE_REVISAO_SISTEMA)


def _bloco_aplicacao_usufruiu(frases: dict[str, Any], artigo_servidor: str) -> str:
    """Parágrafos da aplicação aos assentamentos. Sem relato, um colchete só."""
    if not frases.get("relato"):
        return _paragrafo_usufruiu(
            _span_revisao(
                "[quinquênios usufruídos e interrompidos]",
                CLASSE_REVISAO_PENDENTE,
            )
        )
    pessoa = html.escape(artigo_servidor, quote=True)
    partes: list[str] = []
    if frases.get("aplicacao_usufruidos"):
        partes.append(_paragrafo_usufruiu(
            "Aplicadas tais premissas aos assentamentos funcionais, tem-se que "
            + _span_revisao(frases["aplicacao_usufruidos"], CLASSE_REVISAO_SISTEMA)
            + "."
        ))
    if frases.get("fechamento_usufruidos"):
        partes.append(_paragrafo_usufruiu(
            _span_revisao(frases["fechamento_usufruidos"], CLASSE_REVISAO_SISTEMA)
            + f" a que {pessoa} fez jus."
        ))
    if frases.get("aplicacao_interrompidos"):
        partes.append(_paragrafo_usufruiu(
            _span_revisao(frases["aplicacao_interrompidos"], CLASSE_REVISAO_SISTEMA)
        ))
    return "".join(partes)


def _trecho_tempo_usufruiu(inicio: Any, dias_averbacao: Any, professor: bool) -> str:
    """Tempo e averbação em azul. Sem nomeação, o colchete inteiro. Sem averbação, só esse pedaço."""
    frase = frase_tempo_servico(inicio, dias_averbacao, professor=professor, referencia=date.today())
    if not frase["tempo"]:
        return _span_revisao(
            "[tempo de serviço, prestação ao Estado e averbação]",
            CLASSE_REVISAO_PENDENTE,
        )
    tempo = _span_revisao(frase["tempo"], CLASSE_REVISAO_SISTEMA)
    if frase["averbacao"] == "desconhecida":
        return (
            tempo
            + ", "
            + _span_revisao("[prestação ao Estado e averbação]", CLASSE_REVISAO_PENDENTE)
        )
    if not frase["complemento"]:
        return tempo
    return tempo + ", " + _span_revisao(frase["complemento"], CLASSE_REVISAO_SISTEMA)


def _trecho_legitimidade_usufruiu(modo: str, de_servidor: str) -> str:
    """O parêntese só entra quando toda suspensão ou interrupção é licença médica."""
    if modo != "medica":
        return ""
    pessoa = html.escape(de_servidor, quote=True)
    return (
        " - "
        + _span_revisao("as licenças médicas", CLASSE_REVISAO_SISTEMA)
        + f" {pessoa} "
        + _span_revisao(
            "são todas regulares e foram devidamente concedidas",
            CLASSE_REVISAO_SISTEMA,
        )
        + " -"
    )


def _bloco_afastamentos_usufruiu(frases: dict[str, Any]) -> str:
    """Sem suspensão nem interrupção, o parágrafo sai. Sigla faltando deixa o colchete."""
    modo = frases.get("afastamentos") or "vermelho"
    if modo == "nao":
        return ""
    partes: list[str] = []
    texto = str(frases.get("descricao_afastamentos") or "")
    if texto:
        partes.append(_paragrafo_usufruiu(
            "<i>" + _span_revisao(texto, CLASSE_REVISAO_SISTEMA) + "</i>"
        ))
    if modo != "texto":
        partes.append(_paragrafo_usufruiu(
            "<i>"
            + _span_revisao(
                "[descrever os afastamentos que suspenderam ou interromperam cada período]",
                CLASSE_REVISAO_PENDENTE,
            )
            + "</i>"
        ))
    return "".join(partes)


def _abertura_lei_usufruiu(frases: dict[str, Any]) -> str:
    """A frase do reinício sai quando a contagem não esbarra na lei de 2020."""
    modo = frases.get("reinicio") or "vermelho"
    if modo == "nao":
        return ""
    if modo == "data" and frases.get("reinicio_data"):
        return _span_revisao(
            "A contagem reiniciada em "
            f"{frases['reinicio_data']} não teve como se completar. ",
            CLASSE_REVISAO_SISTEMA,
        )
    return (
        _span_revisao(
            "[contagem reiniciada que não se completou antes da lei]",
            CLASSE_REVISAO_PENDENTE,
        )
        + " "
    )


def _clausula_reinicio_usufruiu(frases: dict[str, Any]) -> str:
    modo = frases.get("reinicio") or "vermelho"
    if modo == "nao":
        return ""
    if modo == "data" and frases.get("reinicio_data"):
        fato = _span_revisao(
            f"a contagem reiniciada em {frases['reinicio_data']}",
            CLASSE_REVISAO_SISTEMA,
        )
    else:
        fato = _span_revisao(
            "[contagem que não se completou antes da extinção do instituto]",
            CLASSE_REVISAO_PENDENTE,
        )
    return (
        f", sem que {fato} pudesse completar-se antes da extinção do instituto "
        "pela Lei estadual nº 20.757/2020"
    )


def _conclusao_usufruiu(
    frases: dict[str, Any],
    *,
    prorrogacao: bool,
    artigo_interessado: str,
) -> str:
    """Conclusão. Prorrogação e concessão mudam o pedido e o fecho."""
    objeto = "prorrogação" if prorrogacao else "concessão"
    fecho = (
        "nova concessão, prorrogação ou fracionamento"
        if prorrogacao else "nova concessão"
    )
    ordinais = _azul_ou_pendente(frases.get("ordinais", ""), "[quinquênios usufruídos]")
    meses = _azul_ou_pendente(frases.get("meses", ""), "[meses usufruídos]")
    passo = ""
    periodos = frases.get("periodos_interrompidos") or ""
    if periodos:
        motivo_txt = str(frases.get("motivo") or "")
        if motivo_txt:
            motivo = _span_revisao(motivo_txt, CLASSE_REVISAO_SISTEMA)
        else:
            motivo = _span_revisao("[motivo da interrupção]", CLASSE_REVISAO_PENDENTE)
        verbo = "foi interrompido" if frases.get("um_interrompido") else "foram interrompidos"
        passo = (
            ", ao passo que "
            + _span_revisao(periodos, CLASSE_REVISAO_SISTEMA)
            + f" {verbo}, em razão de {motivo}"
        )
    pessoa = html.escape(artigo_interessado, quote=True)
    return (
        "Conclui-se pelo <b>indeferimento</b> do pedido de "
        f"{objeto} de licença-prêmio, porquanto {pessoa} implementou e usufruiu "
        f"integralmente {ordinais}, totalizando {meses} de afastamento{passo}, "
        "nos termos dos arts. 112 e 113 da Lei estadual nº 13.909/2001"
        f"{_clausula_reinicio_usufruiu(frases)}, inexistindo, portanto, saldo de período "
        f"adquirido e não fruído apto a autorizar {fecho}."
    )


def _aviso_cargo_usufruiu(professor: bool) -> str:
    """A minuta colada é a do magistério. Cargo administrativo trava o incluir."""
    if professor:
        return ""
    return _paragrafo_usufruiu(
        _span_revisao(
            "[minuta do magistério; reescrever os fundamentos se o cargo não for de professor]",
            CLASSE_REVISAO_PENDENTE,
        )
    )


def _preencher_usufruiu_todas(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
) -> None:
    """
    Teor de quem já usufruiu todas.
    Gozo em curso escreve prorrogação. Sem gozo, concessão.
    A concordância fica na cor do texto.
    """
    flexao = _flexao_usufruiu_todas(dados.get("sexo"))
    valores.update(flexao)
    prorrogacao = bool(_data_dia_br(tokens.get("gozo_em_curso_inicio")))
    if prorrogacao:
        valores["objeto_pedido"] = "prorrogação"
        valores["deferir_objeto"] = "a prorrogação requerida"
        valores["nome_figura"] = "A prorrogação"
    else:
        valores["objeto_pedido"] = "concessão"
        valores["deferir_objeto"] = "o requerimento"
        valores["nome_figura"] = "A concessão"
    valores["frase_destino_cre"] = _frase_destino_prorrogacao(
        dados.get("cre"), dados.get("lotacao"),
    )
    valores["trecho_nomeacao"] = _trecho_nomeacao_usufruiu(
        dados.get("data_inicio_vinculo"),
        flexao.get("nomeado", "nomeado(a)"),
    )
    professor = _eh_professor_lp(tokens.get("tipo_cargo"), dados.get("cargo_atual"))
    frases = frases_usufruiu_todas(
        tokens.get("quinquenios"),
        tokens.get("meses_usufruidos"),
    )
    valores["trecho_tempo"] = _trecho_tempo_usufruiu(
        dados.get("data_inicio_vinculo"),
        tokens.get("dias_averbacao"),
        professor,
    )
    valores["trecho_legitimidade"] = _trecho_legitimidade_usufruiu(
        str(frases.get("legitimidade") or "vermelho"),
        flexao.get("de_servidor", "do(a) servidor(a)"),
    )
    valores["bloco_afastamentos"] = _bloco_afastamentos_usufruiu(frases)
    valores["abertura_lei"] = _abertura_lei_usufruiu(frases)
    valores["relato_quinquenios"] = _azul_ou_pendente(
        frases.get("relato", ""),
        "[quinquênios usufruídos e interrompidos]",
    )
    valores["conta_usufruidos"] = _azul_ou_pendente(
        frases.get("conta_usufruidos", ""),
        "[quinquênios usufruídos]",
    )
    valores["conta_pendente"] = _azul_ou_pendente(
        frases.get("conta_pendente", ""),
        "[quinquênio pendente de gozo]",
    )
    valores["bloco_aplicacao"] = _bloco_aplicacao_usufruiu(
        frases, flexao.get("artigo_servidor", "o(a) servidor(a)"),
    )
    valores["conclusao"] = _conclusao_usufruiu(
        frases,
        prorrogacao=prorrogacao,
        artigo_interessado=flexao.get("artigo_interessado", "o(a) interessado(a)"),
    )
    valores["aviso_cargo"] = _aviso_cargo_usufruiu(professor)


_FUNDAMENTO_PROFESSOR_APOSENTADORIA = (
    "no art. 109 da Lei estadual nº 13.909/2001 e preservada, quanto aos "
    "períodos já adquiridos, pelo art. 3º das Disposições Transitórias da "
    "Lei estadual nº 20.757/2020"
)
_FUNDAMENTO_ADMIN_APOSENTADORIA = (
    "no art. 243 da Lei estadual nº 10.460/1988 e preservada, quanto aos "
    "períodos já adquiridos, pelo art. 290 da Lei estadual nº 20.756/2020"
)
_FRASE_MOMENTO_APOSENTADORIA = "antes da decisão do requerimento"


def _exigir_dados_perda_objeto_aposentadoria(valores: dict[str, str]) -> None:
    """Para o visualizar quando falta nome já foi recusado antes. Aqui, o resto."""
    faltas: list[str] = []
    if not _texto_presente(valores.get("cargo", "")):
        faltas.append("cargo")
    if not _texto_presente(valores.get("vinculo", "")):
        faltas.append("vínculo")
    if not _texto_presente(valores.get("evento_requerimento", "")):
        faltas.append("requerimento")
    if not faltas:
        return
    if len(faltas) == 1:
        raise MontagemDespachoSuplicError(f"Falta {faltas[0]} para montar o despacho.")
    lista = ", ".join(faltas[:-1]) + " e " + faltas[-1]
    raise MontagemDespachoSuplicError(f"Faltam {lista} para montar o despacho.")


def _trecho_lotacao_perda_objeto(lotacao: str) -> str:
    """Lotação em negrito azul. Sem nome, fica a unidade de lotação e não trava."""
    if not _texto_presente(lotacao):
        return "na unidade de lotação"
    nome = f"<b>{_span_revisao(lotacao, CLASSE_REVISAO_SISTEMA)}</b>"
    return f"na {nome}"


def _trecho_nomeacao_perda_objeto(data_inicio: Any, nomeado: str) -> str:
    """Oração inteira em azul. Sem data, sai da frase."""
    data = _data_dia_br(data_inicio)
    if not data:
        return ""
    return _span_revisao(f"{nomeado} em {data},", CLASSE_REVISAO_SISTEMA) + " "


def _texto_oficio_perda_objeto(de_interessado: str) -> str:
    return (
        "Registre-se, por oportuno, que o processo de aposentadoria "
        f"{de_interessado} seguiu o seu curso regular, sem que a pendência do "
        "presente requerimento o condicionasse, sobrestasse ou de qualquer modo "
        "retardasse, e que não houve, tampouco caberia, concessão de licença de "
        "ofício, por iniciativa da Administração, à revelia da manifestação de "
        f"vontade {de_interessado}."
    )


def _colchete_perda_objeto(rotulo: str) -> str:
    return _span_revisao(rotulo, CLASSE_REVISAO_PENDENTE)


def _preencher_colchetes_perda_objeto(valores: dict[str, str]) -> None:
    """Trechos que o analista reescreve. Nascem vermelhos e travam o incluir."""
    valores["bloco_manifestacoes"] = (
        '<p class="Texto_Justificado_Recuo_Primeira_Linha"><i>'
        + _colchete_perda_objeto(
            "[Manifestações da unidade escolar, da Coordenação Regional "
            "e das unidades diligenciadas, quando houver.]"
        )
        + "</i></p>"
    )
    valores["bloco_juntada"] = _colchete_perda_objeto(
        "[Juntar cópia aos autos do processo de aposentadoria, "
        "para os fins que couberem.]"
    )
    valores["data_portaria"] = _colchete_perda_objeto("[data da portaria]")
    valores["data_inatividade"] = _colchete_perda_objeto("[data da inatividade]")


def _dia_seguinte_br(data_br: str) -> str:
    """Dia seguinte de DD/MM/AAAA. Data inválida volta vazia."""
    partes = data_br.split("/")
    if len(partes) != 3:
        return ""
    try:
        dia = date(int(partes[2]), int(partes[1]), int(partes[0]))
    except ValueError:
        return ""
    seguinte = dia + timedelta(days=1)
    return seguinte.strftime("%d/%m/%Y")


def _preencher_data_portaria_perda_objeto(
    valores: dict[str, str],
    tokens: dict[str, Any],
    data_iso: str,
) -> None:
    """
    Busca a frase da portaria no caderno da publicação.

    Uma data só sai em azul. Sem número, sem frase ou data ambígua, fica o colchete.
    """
    portaria = _texto_token(tokens.get("portaria"))
    data = ""
    if data_iso and portaria:
        data = consultar_data_portaria_doe(
            data_iso,
            portaria,
            _texto_token(tokens.get("processo_aposentadoria")),
        )
    if data:
        valores["data_portaria"] = _span_revisao(data, CLASSE_REVISAO_SISTEMA)
        return
    valores["data_portaria"] = _colchete_perda_objeto("[data da portaria]")


def _preencher_doe_perda_objeto(
    valores: dict[str, str],
    tokens: dict[str, Any],
) -> None:
    """
    Data de publicação consulta o catálogo e a busca do DOE.

    Com um único número naquele dia, número, data e o dia seguinte
    (inatividade) saem em azul. A data da portaria sai da frase do caderno.
    Falha de consulta deixa o colchete e o Visualizar segue.
    """
    data_iso = _texto_token(tokens.get("data_publicacao_aposentadoria"))
    numero = consultar_numero_edicao_doe(data_iso) if data_iso else ""
    data_br = _data_dia_br(data_iso) if numero else ""
    seguinte = _dia_seguinte_br(data_br) if data_br else ""
    if numero and data_br and seguinte:
        valores["doe_numero"] = _span_revisao(numero, CLASSE_REVISAO_SISTEMA)
        valores["doe_data"] = _span_revisao(data_br, CLASSE_REVISAO_SISTEMA)
        valores["data_inatividade"] = _span_revisao(seguinte, CLASSE_REVISAO_SISTEMA)
    else:
        valores["doe_numero"] = _colchete_perda_objeto("[número do DOE]")
        valores["doe_data"] = _colchete_perda_objeto("[data do DOE]")
        valores["data_inatividade"] = _colchete_perda_objeto("[data da inatividade]")
    _preencher_data_portaria_perda_objeto(valores, tokens, data_iso)


def _preencher_contas_perda_objeto(
    valores: dict[str, str],
    tokens: dict[str, Any],
) -> None:
    """Discriminação vazia trava. Saldo zero fica azul e não trava."""
    quinquenios = tokens.get("quinquenios")
    contas = contas_texto_perda_objeto(quinquenios)
    valores["conta_implementados"] = _span_revisao(
        contas["conta_implementados"], CLASSE_REVISAO_SISTEMA,
    )
    usufruidos = contas["trecho_usufruidos"]
    valores["trecho_usufruidos"] = (
        _span_revisao(usufruidos, CLASSE_REVISAO_SISTEMA) if usufruidos else ""
    )
    valores["conta_remanescente"] = _span_revisao(
        contas["conta_remanescente"], CLASSE_REVISAO_SISTEMA,
    )
    valores["trecho_periodos_pedido"] = _span_revisao(
        frase_periodos_usufruidos_perda(quinquenios),
        CLASSE_REVISAO_SISTEMA,
    )
    valores["fecho_conta_perda"] = fecho_conta_perda_objeto(
        usufruidos,
        contas["conta_remanescente"],
    )
    lista = html_lista_discriminacao_perda(quinquenios)
    if lista:
        valores["discriminacao_quinquenios"] = lista
        return
    valores["discriminacao_quinquenios"] = (
        '<p class="Texto_Justificado_Recuo_Primeira_Linha">'
        + _colchete_perda_objeto("[discriminar quinquênios]")
        + "</p>"
    )


def _preencher_gozo_perda_objeto(
    valores: dict[str, str],
    tokens: dict[str, Any],
    de_interessado: str,
) -> None:
    """
    Gozo em curso hoje deixa a frase e o ofício em colchete.
    Início ainda no futuro não preenche gozo_em_curso_inicio: a frase sai pronta.
    """
    texto_oficio = _texto_oficio_perda_objeto(de_interessado)
    em_curso = bool(_data_dia_br(tokens.get("gozo_em_curso_inicio")))
    if em_curso:
        valores["frase_momento"] = _colchete_perda_objeto(_FRASE_MOMENTO_APOSENTADORIA)
        valores["paragrafo_oficio"] = _colchete_perda_objeto(texto_oficio)
        return
    valores["frase_momento"] = html.escape(_FRASE_MOMENTO_APOSENTADORIA)
    valores["paragrafo_oficio"] = html.escape(texto_oficio)


def _preencher_eventos_perda_objeto(
    valores: dict[str, str],
    processo: str,
    evento_requerimento: str,
    evento_ficha: str,
) -> None:
    """
    Sem evento da ficha, a data fica no texto e o número não entra.
    Esse vazio não usa colchete vermelho, então o incluir não trava por isso.
    """
    data_requerimento, _link = _consultar_geracao_documento(processo, evento_requerimento)
    valores["data_requerimento"] = _azul_ou_pendente(
        data_requerimento, "[data do requerimento]",
    )
    valores["ancora_requerimento"] = _ancora_evento_despacho(
        evento_requerimento, valores.get("link_acesso", ""),
    )
    if not _texto_presente(evento_ficha):
        valores["data_ficha"] = html.escape("[data da ficha]")
        valores["trecho_evento_ficha"] = ""
        return
    data_ficha, link_ficha = _consultar_geracao_documento(processo, evento_ficha)
    valores["data_ficha"] = _azul_ou_pendente(data_ficha, "[data da ficha]")
    ancora = _numero_evento_revisao(evento_ficha, link_ficha)
    valores["trecho_evento_ficha"] = f" (evento nº {ancora})"


def _preencher_perda_objeto_aposentadoria(
    valores: dict[str, str],
    tokens: dict[str, Any],
    dados: dict[str, Any],
    processo: str,
    evento_requerimento: str,
    evento_ficha: str,
) -> None:
    """Teor de extinção por aposentadoria. A concordância fica na cor do texto."""
    _exigir_dados_perda_objeto_aposentadoria(valores)
    flexao = _flexao_pessoa(dados.get("sexo"))
    valores.update(flexao)
    valores["nome"] = valores.get("nome_servidor", "")
    professor = _eh_professor_lp(tokens.get("tipo_cargo"), dados.get("cargo_atual"))
    fundamento = (
        _FUNDAMENTO_PROFESSOR_APOSENTADORIA
        if professor else _FUNDAMENTO_ADMIN_APOSENTADORIA
    )
    valores["fundamento_legal"] = _span_revisao(fundamento, CLASSE_REVISAO_SISTEMA)
    destino = _frase_destino_prorrogacao(dados.get("cre"), dados.get("lotacao"))
    valores["frase_destino_cre"] = destino
    valores["destino_cre"] = destino
    valores["trecho_lotacao"] = _trecho_lotacao_perda_objeto(valores.get("lotacao", ""))
    valores["trecho_nomeacao"] = _trecho_nomeacao_perda_objeto(
        dados.get("data_inicio_vinculo"),
        flexao.get("nomeado", "nomeado(a)"),
    )
    valores["processo_aposentadoria"] = _azul_ou_pendente(
        _texto_token(tokens.get("processo_aposentadoria")),
        "[processo de aposentadoria]",
    )
    valores["portaria"] = _azul_ou_pendente(
        _texto_token(tokens.get("portaria")),
        "[número da portaria]",
    )
    _preencher_contas_perda_objeto(valores, tokens)
    _preencher_colchetes_perda_objeto(valores)
    _preencher_doe_perda_objeto(valores, tokens)
    _preencher_gozo_perda_objeto(
        valores, tokens, flexao.get("de_interessado", "do(a) interessado(a)"),
    )
    _preencher_eventos_perda_objeto(
        valores, processo, evento_requerimento, evento_ficha,
    )


def montar_conteudo_secoes_despacho_suplic(
    vinculo_id: int | str,
    nome_analista: str | None = None,
    template_id: str | None = None,
    evento_requerimento: str | None = None,
    evento_ficha: str | None = None,
    evento_concessorio: str | None = None,
    processo: str | None = None,
    inicio_gozo: str | None = None,
    usar_gozo_do_processo: bool = False,
    meses_modal: int | None = None,
    priorizar_modal: bool = False,
) -> list[dict[str, Any]]:
    """
    Lê o template em Z:, substitui placeholders e retorna ConteudoSecoes para a API LP.
    """
    template_escolhido = str(template_id or "").strip()
    if not template_escolhido:
        raise MontagemDespachoSuplicError("Selecione o modelo do despacho.")
    if template_escolhido == ID_PERDA_OBJETO and not teor_despacho_perda_objeto_cadastrado():
        raise MontagemDespachoSuplicError(MENSAGEM_TEOR_PERDA_OBJETO_AUSENTE)
    if (
        template_escolhido in IDS_CONCESSORIO
        and not usar_gozo_do_processo
        and not formatar_data_br(inicio_gozo)
    ):
        raise MontagemDespachoSuplicError("Informe a data de início do gozo.")
    caminho = caminho_template_despacho_suplic(template_escolhido)

    resposta = buscar_dados_do_servidor_service(vinculo_id)
    dados = resposta.get("data") or {}

    try:
        with open(caminho, encoding="utf-8") as arquivo:
            template = arquivo.read()
    except FileNotFoundError as error:
        raise MontagemDespachoSuplicError(
            "Template do despacho SUPLIC não encontrado em Z:. "
            f"Verifique o arquivo {os.path.basename(caminho)}."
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

    processo_txt = _texto_token(processo)
    if not processo_txt:
        raise MontagemDespachoSuplicError("Processo não informado para montar o despacho.")

    tokens = _corpo_tokens_teor(
        tokens_teor_despacho_lp_bff_service({
            "processo": processo_txt,
            "vinculo_id": vinculo_id,
        })
    )

    evento_req = _texto_token(evento_requerimento) or _texto_token(
        tokens.get("evento_requerimento")
    )
    evento_ficha_txt = _texto_token(evento_ficha) or _texto_token(tokens.get("evento_ficha"))
    evento_concessorio = _texto_token(evento_concessorio) or _texto_token(
        tokens.get("evento_concessorio")
    )
    eh_concessorio = template_escolhido in IDS_CONCESSORIO

    # @nome_interessado@ / @nome_servidor@ na linha "Interessado(a)" vêm do template da série
    # Despacho no SEI (não do HTML em Z:). A API LP envia Interessados no incluir_documento.
    valores = {
        "cpf": cpf_formatado,
        "cargo": _formatar_cargo_despacho(
            dados.get("cargo_atual"),
            dados.get("nivel_salarial"),
        ),
        "lotacao": str(dados.get("lotacao") or "-"),
        "cre": _nome_cre_curto(dados.get("cre")),
        "assunto": ASSUNTO_FIXO,
        "nome_interessado": nome_servidor,
        "nome_servidor": nome_servidor,
        "nome_analista": nome_analista_txt.upper(),
        "evento_requerimento": evento_req,
        "evento_ficha": evento_ficha_txt,
        "nome_cre": _formatar_nome_cre(
            dados.get("cre"), template_escolhido, dados.get("lotacao"),
        ),
        "vinculo": str(dados.get("vinculo") or "-").strip() or "-",
        "quinquenios_usufruidos_ordinais": _texto_token(
            tokens.get("quinquenios_usufruidos_ordinais")
        ),
        "quinquenios_interrompidos_ordinais": _texto_token(
            tokens.get("quinquenios_interrompidos_ordinais")
        ),
        "trecho_interrompidos": trecho_quinquenios_interrompidos(
            tokens.get("quinquenios_interrompidos_ordinais"),
            evento_ficha_txt,
        ),
        "quinquenios_ordinais": _texto_token(tokens.get("quinquenios_ordinais")),
        "meses_usufruidos_extenso": _texto_token(tokens.get("meses_usufruidos_extenso")),
        "quinquenios": html_lista_quinquenios(
            tokens.get("quinquenios"),
            revisao_concessorio=eh_concessorio,
        ),
        "periodos_usufruidos": "",
        "evento_concessorio": evento_concessorio,
        "link_acesso": _link_acesso_documento(evento_req),
        "link_acesso_concessorio": _link_acesso_documento(evento_concessorio),
    }
    _aplicar_gozo_concessorio(
        valores,
        tokens,
        do_processo=usar_gozo_do_processo and eh_concessorio,
        inicio_informado=inicio_gozo,
        revisao=eh_concessorio,
        meses_modal=meses_modal,
        priorizar_modal=priorizar_modal and eh_concessorio,
    )
    if (
        eh_concessorio
        and not usar_gozo_do_processo
        and _meses_positivos(valores.get("qtd_meses")) <= 0
    ):
        raise MontagemDespachoSuplicError(
            "Informe a quantidade de meses antes de gerar o despacho."
        )
    funcao_despacho = str(dados.get("funcao") or "").strip()
    if funcao_despacho:
        valores["funcao"] = funcao_despacho
    else:
        enderecamento = remover_paragrafo_funcao(enderecamento)

    texto_novo = template_escolhido in IDS_CONCESSORIO_TEXTO_NOVO
    eh_encaminhamento = template_escolhido == ID_ENCAMINHAMENTO_GEMOS_CORSET
    eh_prorrogacao = template_escolhido == ID_CONCESSORIO_PRORROGACAO
    eh_usufruiu_todas = template_escolhido == ID_USUFRUIU_TODAS
    eh_perda_aposentadoria = template_escolhido == ID_PERDA_OBJETO_APOSENTADORIA
    if texto_novo:
        _preencher_concessorio_texto_novo(valores, tokens, dados)
    if eh_prorrogacao:
        _preencher_concessorio_prorrogacao(
            valores,
            tokens,
            dados,
            _geracao_citacoes_prorrogacao(
                processo_txt,
                requerimento=evento_req,
                ficha=evento_ficha_txt,
                corset=_texto_token(tokens.get("evento_certidao_corset")),
                gemos=_texto_token(tokens.get("evento_despacho_gemos")),
            ),
        )
    if eh_usufruiu_todas:
        _preencher_usufruiu_todas(valores, tokens, dados)
    if eh_perda_aposentadoria:
        _preencher_perda_objeto_aposentadoria(
            valores,
            tokens,
            dados,
            processo_txt,
            evento_req,
            evento_ficha_txt,
        )
    if eh_encaminhamento:
        _preencher_encaminhamento_gemos_corset(
            valores,
            tokens,
            dados,
            evento_req,
            evento_ficha_txt,
        )
    if texto_novo:
        enderecamento = _substituir_placeholders_concessorio(
            enderecamento, valores, marcar_sobra=False,
        )
        corpo = _substituir_placeholders_concessorio(corpo, valores, marcar_sobra=False)
    elif eh_encaminhamento:
        enderecamento = _substituir_placeholders_concessorio(
            enderecamento,
            valores,
            marcar_sobra=False,
            chaves_revisao=CHAVES_REVISAO_ENCAMINHAMENTO,
        )
        corpo = _substituir_placeholders_concessorio(
            corpo,
            valores,
            marcar_sobra=False,
            chaves_revisao=CHAVES_REVISAO_ENCAMINHAMENTO,
        )
    elif eh_prorrogacao:
        enderecamento = _substituir_placeholders_concessorio(
            enderecamento,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )
        corpo = _substituir_placeholders_concessorio(
            corpo,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )
    elif eh_usufruiu_todas:
        enderecamento = _substituir_placeholders_concessorio(
            enderecamento,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )
        corpo = _substituir_placeholders_concessorio(
            corpo,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )
    elif eh_perda_aposentadoria:
        enderecamento = _substituir_placeholders_concessorio(
            enderecamento,
            valores,
            chaves_revisao=CHAVES_REVISAO_PERDA_OBJETO_APOSENTADORIA,
        )
        corpo = _substituir_placeholders_concessorio(
            corpo,
            valores,
            chaves_revisao=CHAVES_REVISAO_PERDA_OBJETO_APOSENTADORIA,
        )
    elif eh_concessorio:
        enderecamento = _substituir_placeholders_concessorio(enderecamento, valores)
        corpo = _substituir_placeholders_concessorio(corpo, valores)
    else:
        enderecamento = _substituir_placeholders_despacho(enderecamento, valores)
        corpo = _substituir_placeholders_despacho(corpo, valores)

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
