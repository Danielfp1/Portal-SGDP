"""Montagem do HTML do despacho GEMOS a partir dos templates em Z:."""

from __future__ import annotations

import html
import os
import unicodedata
from datetime import timedelta
from typing import Any

from requests import RequestException

from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
    buscar_dados_do_servidor_service,
    detalhar_documentos_processo_lp_service,
    estado_relatorio_de_modulacao_bff_service,
    get_link_documento_lp_service,
    link_documento_despacho_gemos_bff_service,
)
from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    _parse_data,
    _somar_meses,
)
from app.services.sistema_de_licenca_premio.utils import (
    formatar_data_br,
    mascarar_cpf_sigla,
)

DIR_TEMPLATES_SEI = (
    r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"
)

MODELO_DESPACHO_GEMOS_GERA_CONTRATO = "gera_contrato"
MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO = "nao_gera_contrato"

ARQUIVOS_TEMPLATE_DESPACHO_GEMOS = {
    MODELO_DESPACHO_GEMOS_GERA_CONTRATO: "despacho_gemos_gera_contrato.html",
    MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO: "despacho_gemos_nao_gera_contrato.html",
}

ARQUIVOS_TEMPLATE_DESPACHO_GEMOS_PROFESSOR = {
    MODELO_DESPACHO_GEMOS_GERA_CONTRATO: "despacho_gemos_professor_gera_contrato.html",
    MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO: "despacho_gemos_professor_nao_gera_contrato.html",
}

MARKER_ENDERECAMENTO = "<!-- Endereçamento-assunto -->"
MARKER_CORPO = "<!-- Corpo do Texto -->"
PLACEHOLDER_MANIFESTACAO_CRE = "<INSERIR_MANIFESTAÇÃO>"
PLACEHOLDER_QTD_AULAS = "<INSERIR_QTD_AULAS>"
EVENTOS_GRAVADOS_CITADOS = (
    "evento_anexo_gemos",
    "evento_despacho_suplic",
    "evento_requerimento",
)
CHAVES_HTML_DESPACHO_GEMOS = frozenset(
    {*EVENTOS_GRAVADOS_CITADOS, "evento_cre", "evento_unidade"}
)
EVENTO_UNIDADE_PARA_PREENCHER = "[Nº]"
REFERENCIA_DOCUMENTO_CRE_PARA_PREENCHER = "Ofício nº [Nº]/[ANO]/SEDUC"
CONCLUSAO_CRE_PARA_PREENCHER = (
    "[não gerará contratação temporária / gerará contratação temporária / "
    "não se pronunciou de forma conclusiva]"
)
TEXTOS_CONCLUSAO_CRE = {
    "nao_gerara_contratacao": "não gerará contratação temporária",
    "gerara_contratacao": "gerará contratação temporária",
    "nao_se_pronunciou": "não se pronunciou de forma conclusiva",
}
TRECHO_LOTACAO_SECUNDARIA_PARA_PREENCHER = " [e na [OUTRA UNIDADE], em lotação secundária]"
DATA_BASE_CONSULTA_PARA_PREENCHER = "[DATA-BASE DA CONSULTA]"
DATA_CONSULTA_PARA_PREENCHER = "[DATA DA CONSULTA]"
MUNICIPIO_PARA_PREENCHER = "[MUNICÍPIO]"
CARGA_HORARIA_PARA_PREENCHER = "[20/30/40]"
TRECHO_PERIODO_REQUERIMENTO_PARA_PREENCHER = (
    ", que requer Licença Prêmio, pelo período de [DATA INICIAL] a [DATA FINAL]"
)
COMPONENTE_CURRICULAR_PARA_PREENCHER = "[COMPONENTE CURRICULAR]"
DATA_INICIAL_CONCEDIDO_PARA_PREENCHER = "[DATA_INICIAL_CONCEDIDO]"
DATA_FINAL_CONCEDIDO_PARA_PREENCHER = "[DATA_FINAL_CONCEDIDO]"
RAMO_VEDACAO_ELEITORAL_PARA_PREENCHER = (
    "[recaindo o afastamento, total ou parcialmente, sobre o período de vedação, "
    "a eventual necessidade de substituição não poderá ser suprida por contratação "
    "temporária, de sorte que as turmas permanecerão sem professor do componente / "
    "não recaindo o afastamento sobre o referido período, a vedação eleitoral não "
    "incide na espécie]"
)
TEXTOS_RAMO_VEDACAO_ELEITORAL = {
    "recai": (
        "recaindo o afastamento, total ou parcialmente, sobre o período de vedação, "
        "a eventual necessidade de substituição não poderá ser suprida por contratação "
        "temporária, de sorte que as turmas permanecerão sem professor do componente"
    ),
    "nao_recai": (
        "não recaindo o afastamento sobre o referido período, a vedação eleitoral "
        "não incide na espécie"
    ),
}
RAMO_CONFIRMACAO_CRE_PARA_PREENCHER = (
    "[os dados ora apurados confirmam integralmente o ali consignado / "
    "impõe-se registrar divergência, porquanto aquela Coordenação consignou a "
    "inexistência de geração de contrato, ao passo que os registros de modulação "
    "desta Gerência revelam [descrever o fundamento concreto da divergência: "
    "inexistência de efetivo habilitado disponível no município; professor indicado "
    "para absorção já modulado em carga horária máxima; aulas apontadas como "
    "absorvíveis que integram componente diverso; déficit preexistente não "
    "considerado], razão pela qual prevalece, para os fins desta análise, o quadro "
    "extraído dos registros oficiais, sem prejuízo de eventual retificação pela "
    "unidade de origem]"
)
TEXTOS_RAMO_CONFIRMACAO_CRE = {
    "confirma": "os dados ora apurados confirmam integralmente o ali consignado",
    "divergencia": (
        "impõe-se registrar divergência, porquanto aquela Coordenação consignou a "
        "inexistência de geração de contrato, ao passo que os registros de modulação "
        "desta Gerência revelam [descrever o fundamento concreto da divergência: "
        "inexistência de efetivo habilitado disponível no município; professor indicado "
        "para absorção já modulado em carga horária máxima; aulas apontadas como "
        "absorvíveis que integram componente diverso; déficit preexistente não "
        "considerado], razão pela qual prevalece, para os fins desta análise, o quadro "
        "extraído dos registros oficiais, sem prejuízo de eventual retificação pela "
        "unidade de origem"
    ),
}
RESSALVA_VEDACAO_CONCLUSAO = (
    ", ressalvado que, por força da vedação do art. 73, inciso V, da Lei federal "
    "nº 9.504/1997, vigente até 6 de janeiro de 2027, a contratação não poderá ser "
    "efetivada no referido interregno, de modo que os estudantes permanecerão sem "
    "professor do componente, com agravamento do déficit já existente de aulas no "
    "município de {municipio}"
)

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


def cargo_eh_professor(cargo: Any) -> bool:
    """Mesma regra do front (cargoEhProfessor): o cargo contém 'professor'."""
    return "professor" in _texto(cargo).casefold()


def _caminho_template(modelo: str, eh_professor: bool) -> str:
    arquivos = (
        ARQUIVOS_TEMPLATE_DESPACHO_GEMOS_PROFESSOR
        if eh_professor
        else ARQUIVOS_TEMPLATE_DESPACHO_GEMOS
    )
    arquivo = arquivos.get(modelo)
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


def _ler_template(modelo: str, eh_professor: bool) -> tuple[str, str]:
    caminho = _caminho_template(modelo, eh_professor)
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


def _estado_modulacao(processo: str, vinculo_id: int) -> dict[str, Any]:
    """Resposta de estado_relatorio_de_modulacao; dict vazio se a consulta falhar."""
    try:
        estado = estado_relatorio_de_modulacao_bff_service(processo, vinculo_id)
    except (OSError, RequestException, RuntimeError, ValueError):
        return {}
    if not isinstance(estado, dict) or estado.get("status") != "success":
        return {}
    return estado


def _numeros_eventos_gravados(estado: dict[str, Any]) -> dict[str, str]:
    """Número de cada evento de eventos_json citado no despacho; só os preenchidos."""
    eventos = estado.get("eventos")
    if not isinstance(eventos, list):
        return {}
    numeros: dict[str, str] = {}
    for item in eventos:
        if not isinstance(item, dict):
            continue
        chave = str(item.get("chave") or "")
        numero = _texto(item.get("numero"))
        if chave in EVENTOS_GRAVADOS_CITADOS and numero:
            numeros[chave] = numero
    return numeros


def _formatar_data_token(valor: Any) -> str:
    """DD/MM/AAAA a partir de ISO, BR ou date; vazio se inválido."""
    parseado = _parse_data(valor)
    if parseado is not None:
        return parseado.strftime("%d/%m/%Y")
    return formatar_data_br(valor)


def _trecho_periodo_requerimento(
    periodo_informado: Any,
    data_inicial: Any,
    data_final: Any,
) -> str:
    """
    Trecho após @jurisdicao_cre@ no 1º parágrafo (professor).
    False/não → omite. True/sim com datas → preenche. Sem escolha → colchetes.
    """
    escolha = _texto(periodo_informado).casefold()
    if escolha in ("0", "false", "nao", "não"):
        return ""
    if escolha in ("1", "true", "sim"):
        inicio = _formatar_data_token(data_inicial)
        fim = _formatar_data_token(data_final)
        if inicio and fim:
            return (
                f", que requer Licença Prêmio, pelo período de {inicio} a {fim}"
            )
        return TRECHO_PERIODO_REQUERIMENTO_PARA_PREENCHER
    return TRECHO_PERIODO_REQUERIMENTO_PARA_PREENCHER


def _datas_concedidas(
    data_inicial_gozo: Any,
    qtd_meses_concedido: Any,
) -> tuple[str, str]:
    """
    Um único intervalo: início + meses (critério SUPLIC) − 1 dia.
    Só com os dois dados; senão literais para o analista.
    """
    inicio = _parse_data(data_inicial_gozo)
    try:
        meses = int(qtd_meses_concedido)
    except (TypeError, ValueError):
        meses = 0
    if inicio is None or meses <= 0:
        return (
            DATA_INICIAL_CONCEDIDO_PARA_PREENCHER,
            DATA_FINAL_CONCEDIDO_PARA_PREENCHER,
        )
    fim = _somar_meses(inicio, meses) - timedelta(days=1)
    return inicio.strftime("%d/%m/%Y"), fim.strftime("%d/%m/%Y")


def _valores_professor(
    modelo: str,
    estado: dict[str, Any],
    *,
    periodo_requerimento_informado: Any = None,
    data_inicial_periodo: Any = None,
    data_final_periodo: Any = None,
    vedacao_eleitoral: str | None = None,
    confirmacao_cre: str | None = None,
    municipio: str | None = None,
) -> dict[str, str]:
    """Tokens exclusivos do HTML de professor (período, há, CRE, vedação, datas)."""
    ha_nao_ha = (
        "não há"
        if modelo == MODELO_DESPACHO_GEMOS_GERA_CONTRATO
        else "há"
    )
    habilitacao = _texto(estado.get("habilitacao"))
    data_inicial, data_final = _datas_concedidas(
        estado.get("data_inicial_gozo"),
        estado.get("qtd_meses_concedido"),
    )
    vedacao = _texto(vedacao_eleitoral)
    confirmacao = _texto(confirmacao_cre)
    ressalva = ""
    if (
        modelo == MODELO_DESPACHO_GEMOS_GERA_CONTRATO
        and vedacao == "recai"
    ):
        ressalva = RESSALVA_VEDACAO_CONCLUSAO.format(
            municipio=_texto(municipio) or MUNICIPIO_PARA_PREENCHER,
        )
    return {
        "trecho_periodo_requerimento": _trecho_periodo_requerimento(
            periodo_requerimento_informado,
            data_inicial_periodo,
            data_final_periodo,
        ),
        "ha_nao_ha": ha_nao_ha,
        "componente_curricular": habilitacao or COMPONENTE_CURRICULAR_PARA_PREENCHER,
        "ramo_vedacao_eleitoral": TEXTOS_RAMO_VEDACAO_ELEITORAL.get(
            vedacao,
            RAMO_VEDACAO_ELEITORAL_PARA_PREENCHER,
        ),
        "ramo_confirmacao_cre": TEXTOS_RAMO_CONFIRMACAO_CRE.get(
            confirmacao,
            RAMO_CONFIRMACAO_CRE_PARA_PREENCHER,
        ),
        "data_inicial_concedido": data_inicial,
        "data_final_concedido": data_final,
        "ressalva_vedacao_conclusao": ressalva,
    }


def _consultar_documento_gravado(processo: str, vinculo_id: int, numero: str) -> dict[str, str]:
    """LinkAcesso e data de inclusão (DD/MM/AAAA) de evento já em eventos_json."""
    vazio = {"link": "", "data_inclusao": ""}
    try:
        resultado = link_documento_despacho_gemos_bff_service(
            processo=processo,
            vinculo_id=vinculo_id,
            protocolo_documento=numero,
        )
    except (OSError, RequestException, RuntimeError, ValueError):
        return vazio
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        return vazio
    return {
        "link": _texto(resultado.get("link")),
        "data_inclusao": _texto(resultado.get("data_inclusao")),
    }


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
        resultado = detalhar_documentos_processo_lp_service(
            processo,
            [protocolo],
        )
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
    estado: dict[str, Any] | None = None,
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
        "municipio": _texto(dados.get("municipio")) or MUNICIPIO_PARA_PREENCHER,
        "carga_horaria": _texto(dados.get("carga_horaria")) or CARGA_HORARIA_PARA_PREENCHER,
        "documento_cre": nome_cre,
        "evento_cre": _html_evento_anexo(documento_cre, link_cre),
    }
    valores["data_base_consulta"] = DATA_BASE_CONSULTA_PARA_PREENCHER
    valores["data_consulta"] = DATA_CONSULTA_PARA_PREENCHER
    estado_ok = estado if isinstance(estado, dict) else {}
    for chave, numero in _numeros_eventos_gravados(estado_ok).items():
        documento = _consultar_documento_gravado(processo, vinculo_id, numero)
        link = documento["link"]
        valores[chave] = _html_evento_anexo(numero, link)
        if chave == "evento_anexo_gemos" and documento["data_inclusao"]:
            valores["data_base_consulta"] = documento["data_inclusao"]
            valores["data_consulta"] = documento["data_inclusao"]
    return valores


def _referencia_documento_cre(serie_nome: str, referencia: Any) -> str:
    """
    "<Serie.Nome> n º <Numero>/<ano de AndamentoGeracao.DataHora>/<Unidade.Sigla>",
    com os dados que o validar_evento_documento devolveu ao browser.
    Faltando algum, devolve o texto entre colchetes para o analista.
    """
    if not isinstance(referencia, dict):
        return REFERENCIA_DOCUMENTO_CRE_PARA_PREENCHER
    numero = _texto(referencia.get("numero"))
    data_hora = _texto(referencia.get("data_hora_geracao"))
    sigla = _texto(referencia.get("unidade_geracao_sigla"))
    data = data_hora.split(" ")[0]
    ano = data.split("/")[-1] if data.count("/") == 2 else ""
    if not (serie_nome and numero and ano and sigla):
        return REFERENCIA_DOCUMENTO_CRE_PARA_PREENCHER
    return f"{serie_nome} n º {numero}/{ano}/{sigla}"


def _evento_unidade(documento_unidade: str | None, documento_unidade_link: str | None) -> str:
    numero = _texto(documento_unidade)
    if not numero:
        return EVENTO_UNIDADE_PARA_PREENCHER
    link = _texto(documento_unidade_link) or _link_documento_sei(numero)
    return _html_evento_anexo(numero, link)


def _nome_comparavel(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def _trecho_lotacao_secundaria(lotacao_principal: str, lotacoes_modulacao: Any) -> str:
    """
    Trecho entre a lotação principal e a carga horária no modelo de professor.
    Sem a lista da modulação (consulta não chegou), devolve o trecho entre
    colchetes para o analista preencher.
    """
    if not isinstance(lotacoes_modulacao, list):
        return TRECHO_LOTACAO_SECUNDARIA_PARA_PREENCHER
    principal = _nome_comparavel(lotacao_principal)
    secundarias: list[str] = []
    for item in lotacoes_modulacao:
        nome = _texto(item)
        if not nome or _nome_comparavel(nome) == principal:
            continue
        if nome not in secundarias:
            secundarias.append(nome)
    if not secundarias:
        return ""
    unidades = ", ".join(f"na {nome}" for nome in secundarias)
    return f" e {unidades}, em lotação secundária"


def montar_conteudo_secoes_despacho_gemos(
    vinculo_id: int | str,
    processo: str,
    modelo: str,
    documento_cre: str | None = None,
    documento_cre_nome: str | None = None,
    documento_cre_link: str | None = None,
    qtd_aulas: Any = None,
    manifestacao_cre: str | None = None,
    lotacoes_modulacao: Any = None,
    documento_cre_referencia: Any = None,
    documento_unidade: str | None = None,
    documento_unidade_link: str | None = None,
    conclusao_cre: str | None = None,
    periodo_requerimento_informado: Any = None,
    data_inicial_periodo: Any = None,
    data_final_periodo: Any = None,
    vedacao_eleitoral: str | None = None,
    confirmacao_cre: str | None = None,
) -> list[dict[str, str]]:
    """
    Lê o template em Z: pelo modelo do select e pelo cargo, e devolve as quatro seções.
    Professor usa o relatório com análise técnica (uma hipótese de conclusão por modelo).
    Demais cargos: gera_contrato usa o HTML das aulas; nao_gera_contrato, o da função.
    Exige documento_cre (número SEI).
    documento_cre_nome e documento_cre_link (opcionais) evitam consultar o SEI
    de novo quando o front já os obteve no validar_evento_documento.
    manifestacao_cre (opcional) troca <INSERIR_MANIFESTAÇÃO>; sem texto, o
    placeholder permanece.
    <INSERIR_QTD_AULAS> entra em gera_contrato e nos dois modelos de professor,
    com o inteiro já obtido no browser (inclusive 0). Sem número, o placeholder permanece.
    @evento_anexo_gemos@, @evento_despacho_suplic@ e @evento_requerimento@ ficam
    literais quando o evento não está gravado ou a origem falha.
    lotacoes_modulacao (lista de nomes da view, já obtida no browser) monta
    @lotacao_secundaria@ no modelo de professor; sem a lista, o trecho entre
    colchetes permanece para o analista.
    Só no modelo de professor: documento_cre_referencia (numero, data_hora_geracao,
    unidade_geracao_sigla do validar) monta @referencia_documento_cre@;
    documento_unidade (opcional) vira @evento_unidade@; conclusao_cre (id de
    TEXTOS_CONCLUSAO_CRE) vira @conclusao_cre@. Sem o dado, volta o texto entre colchetes.
    periodo_requerimento_informado / datas, vedacao_eleitoral e confirmacao_cre
    vêm do modal (só professor). Datas concedidas e componente saem de
    data_inicial_gozo, qtd_meses_concedido e habilitacao do estado do processo.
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

    eh_professor = cargo_eh_professor(dados.get("cargo_atual"))
    enderecamento, corpo = _ler_template(modelo_escolhido, eh_professor)
    aulas = None
    if eh_professor or modelo_escolhido == MODELO_DESPACHO_GEMOS_GERA_CONTRATO:
        aulas = _inteiro_aulas(qtd_aulas)

    estado = _estado_modulacao(processo_txt, vinculo_id_int)
    valores = _valores_despacho(
        dados,
        processo_txt,
        vinculo_id_int,
        numero_cre,
        documento_cre_nome=documento_cre_nome,
        documento_cre_link=documento_cre_link,
        estado=estado,
    )
    valores["lotacao_secundaria"] = _trecho_lotacao_secundaria(
        valores["lotacao"],
        lotacoes_modulacao,
    )
    if eh_professor:
        valores["referencia_documento_cre"] = _referencia_documento_cre(
            valores["documento_cre"],
            documento_cre_referencia,
        )
        valores["evento_unidade"] = _evento_unidade(documento_unidade, documento_unidade_link)
        valores["conclusao_cre"] = TEXTOS_CONCLUSAO_CRE.get(
            _texto(conclusao_cre),
            CONCLUSAO_CRE_PARA_PREENCHER,
        )
        valores.update(
            _valores_professor(
                modelo_escolhido,
                estado,
                periodo_requerimento_informado=periodo_requerimento_informado,
                data_inicial_periodo=data_inicial_periodo,
                data_final_periodo=data_final_periodo,
                vedacao_eleitoral=vedacao_eleitoral,
                confirmacao_cre=confirmacao_cre,
                municipio=valores["municipio"],
            )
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
