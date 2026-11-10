"""Montagem do HTML do despacho GEMOS a partir dos templates em Z:."""

from __future__ import annotations

import html
import os
import re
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
    MODELO_DESPACHO_GEMOS_GERA_CONTRATO: "despacho_gemos_administrativo_compromete.html",
    MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO: "despacho_gemos_administrativo_nao_compromete.html",
}

ARQUIVOS_TEMPLATE_DESPACHO_GEMOS_PROFESSOR = {
    MODELO_DESPACHO_GEMOS_GERA_CONTRATO: "despacho_gemos_professor_gera_contrato.html",
    MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO: "despacho_gemos_professor_nao_gera_contrato.html",
}

MARKER_ENDERECAMENTO = "<!-- Endereçamento-assunto -->"
MARKER_CORPO = "<!-- Corpo do Texto -->"
PLACEHOLDER_QTD_AULAS = "<INSERIR_QTD_AULAS>"
EVENTOS_GRAVADOS_CITADOS = (
    "evento_anexo_gemos",
    "evento_despacho_suplic",
    "evento_requerimento",
)
CLASSE_REVISAO_SISTEMA = "lp-revisao-sistema"
CLASSE_REVISAO_PENDENTE = "lp-revisao-pendente"
# Valores já vêm escapados e com classe de revisão (ou <a> de evento).
CHAVES_HTML_DESPACHO_GEMOS = frozenset(
    {
        *EVENTOS_GRAVADOS_CITADOS,
        "evento_cre",
        "evento_unidade",
        "nome_servidor",
        "cpf",
        "cargo",
        "lotacao",
        "jurisdicao_cre",
        "funcao",
        "codigo_funcao",
        "municipio",
        "carga_horaria",
        "documento_cre",
        "data_base_consulta",
        "data_consulta",
        "lotacao_secundaria",
        "referencia_documento_cre",
        "conclusao_cre",
        "trecho_periodo_requerimento",
        "ha_nao_ha",
        "componente_curricular",
        "ramo_confirmacao_cre",
        "data_inicial_concedido",
        "data_final_concedido",
    }
)
EVENTO_PARA_PREENCHER = "[evento]"
EVENTO_UNIDADE_PARA_PREENCHER = "[Nº]"
FUNCAO_PARA_PREENCHER = "[FUNÇÃO]"
CODIGO_FUNCAO_PARA_PREENCHER = "[CÓDIGO FUNÇÃO]"
REFERENCIA_DOCUMENTO_CRE_PARA_PREENCHER = "Ofício nº [Nº]/[ANO]/SEDUC"
_TOKEN_SOBRA_RE = re.compile(r"@([a-z0-9_]+)@", re.IGNORECASE)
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
COLCHETE_FUNDAMENTOS_DIVERGENCIA_CRE = (
    "[descrever o fundamento concreto da divergência: "
    "inexistência de efetivo habilitado disponível no município; professor indicado "
    "para absorção já modulado em carga horária máxima; aulas apontadas como "
    "absorvíveis que integram componente diverso; déficit preexistente não "
    "considerado]"
)
TEXTO_RAMO_DIVERGENCIA_CRE = (
    "impõe-se registrar divergência, porquanto aquela Coordenação consignou a "
    "inexistência de geração de contrato, ao passo que os registros de modulação "
    "desta Gerência revelam "
    f"{COLCHETE_FUNDAMENTOS_DIVERGENCIA_CRE}"
    ", razão pela qual prevalece, para os fins desta análise, o quadro "
    "extraído dos registros oficiais, sem prejuízo de eventual retificação pela "
    "unidade de origem"
)
RAMO_CONFIRMACAO_CRE_PARA_PREENCHER = (
    "[os dados ora apurados confirmam integralmente o ali consignado / "
    f"{TEXTO_RAMO_DIVERGENCIA_CRE}]"
)
TEXTOS_RAMO_CONFIRMACAO_CRE = {
    "confirma": "os dados ora apurados confirmam integralmente o ali consignado",
    "divergencia": TEXTO_RAMO_DIVERGENCIA_CRE,
}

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


def _html_revisao(texto: str, *, pendente: bool) -> str:
    """Escapa o texto e envolve com a classe de revisão do preview."""
    classe = CLASSE_REVISAO_PENDENTE if pendente else CLASSE_REVISAO_SISTEMA
    return (
        f'<span class="{classe}">'
        f"{html.escape(_texto(texto), quote=True)}"
        f"</span>"
    )


def _valor_token(chave: str, valor: str) -> str:
    if chave in CHAVES_HTML_DESPACHO_GEMOS:
        return valor
    return html.escape(valor, quote=True)


def _rotulo_token_sobra(chave: str) -> str:
    """Colchete legível a partir da chave interna (@chave@ → [chave com espaços])."""
    return f"[{chave.replace('_', ' ')}]"


def _substituir_tokens_sobrantes(html_template: str) -> str:
    """Troca @chave@ restantes por colchete pendente — o usuário não vê arroba."""

    def _trocar(match: re.Match[str]) -> str:
        return _html_revisao(_rotulo_token_sobra(match.group(1)), pendente=True)

    return _TOKEN_SOBRA_RE.sub(_trocar, html_template)


def _substituir_tokens(html_template: str, valores: dict[str, str]) -> str:
    saida = html_template
    for chave in sorted(valores, key=len, reverse=True):
        saida = saida.replace(f"@{chave}@", _valor_token(chave, valores[chave]))
    return _substituir_tokens_sobrantes(saida)


def _preencher_colchete(html_template: str, colchete: str, *valores: str | None) -> str:
    """
    Troca o colchete âmbar escrito no template pelo valor, em azul.
    Se o colchete aparece mais de uma vez, cada valor vai para uma ocorrência, na ordem.
    Valor vazio mantém a ocorrência âmbar para o analista.
    """
    fila = iter(valores)

    def _trocar(match: re.Match[str]) -> str:
        valor = next(fila, None)
        return _html_revisao(valor, pendente=False) if valor else match.group(0)

    return re.sub(
        re.escape(f'<span class="{CLASSE_REVISAO_PENDENTE}">{colchete}</span>'),
        _trocar,
        html_template,
    )


def _aplicar_qtd_aulas(html_template: str, qtd_aulas: str | None) -> str:
    """Troca <INSERIR_QTD_AULAS> pelo inteiro (azul) ou deixa o placeholder âmbar."""
    if qtd_aulas is not None and _texto(qtd_aulas) != "":
        return html_template.replace(
            PLACEHOLDER_QTD_AULAS,
            _html_revisao(qtd_aulas, pendente=False),
        )
    return html_template.replace(
        PLACEHOLDER_QTD_AULAS,
        _html_revisao(PLACEHOLDER_QTD_AULAS, pendente=True),
    )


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
    Trecho do 1º parágrafo, nos despachos de professor e administrativo.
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


def _fundamentos_divergencia_cre(fundamentos: Any) -> list[str]:
    """Lista limpa dos fundamentos marcados no modal (ordem do payload)."""
    if not isinstance(fundamentos, list):
        return []
    resultado: list[str] = []
    for item in fundamentos:
        texto = _texto(item)
        if texto:
            resultado.append(texto)
    return resultado


def _texto_ramo_confirmacao_cre(
    confirmacao_cre: str | None,
    fundamentos_divergencia_cre: Any = None,
) -> str:
    """Ramo confirma/divergência com classes de revisão; fundamentos preenchem o colchete."""
    confirmacao = _texto(confirmacao_cre)
    if confirmacao == "confirma":
        return _html_revisao(TEXTOS_RAMO_CONFIRMACAO_CRE["confirma"], pendente=False)
    if confirmacao == "divergencia":
        base = TEXTOS_RAMO_CONFIRMACAO_CRE["divergencia"]
        fundamentos = _fundamentos_divergencia_cre(fundamentos_divergencia_cre)
        if fundamentos:
            return _html_revisao(
                base.replace(
                    COLCHETE_FUNDAMENTOS_DIVERGENCIA_CRE,
                    "; ".join(fundamentos),
                    1,
                ),
                pendente=False,
            )
        antes, _, depois = base.partition(COLCHETE_FUNDAMENTOS_DIVERGENCIA_CRE)
        return (
            _html_revisao(antes, pendente=False)
            + _html_revisao(COLCHETE_FUNDAMENTOS_DIVERGENCIA_CRE, pendente=True)
            + _html_revisao(depois, pendente=False)
        )
    return _html_revisao(RAMO_CONFIRMACAO_CRE_PARA_PREENCHER, pendente=True)


def _valores_professor(
    modelo: str,
    estado: dict[str, Any],
    *,
    confirmacao_cre: str | None = None,
    fundamentos_divergencia_cre: Any = None,
) -> dict[str, str]:
    """Tokens exclusivos do HTML de professor (há, CRE, datas)."""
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
    datas_pendentes = data_inicial == DATA_INICIAL_CONCEDIDO_PARA_PREENCHER
    return {
        "ha_nao_ha": _html_revisao(ha_nao_ha, pendente=False),
        "componente_curricular": _html_revisao(
            habilitacao or COMPONENTE_CURRICULAR_PARA_PREENCHER,
            pendente=not bool(habilitacao),
        ),
        "ramo_confirmacao_cre": _texto_ramo_confirmacao_cre(
            confirmacao_cre,
            fundamentos_divergencia_cre,
        ),
        "data_inicial_concedido": _html_revisao(
            data_inicial,
            pendente=datas_pendentes,
        ),
        "data_final_concedido": _html_revisao(
            data_final,
            pendente=datas_pendentes,
        ),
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
    """Âncora com LinkAcesso e classe de revisão; sem link, span azul do número."""
    if not link:
        return _html_revisao(numero, pendente=False)
    href = html.escape(link, quote=True)
    numero_seguro = html.escape(numero, quote=True)
    return (
        f'<a href="{href}" class="{CLASSE_REVISAO_SISTEMA}" '
        f'style="text-decoration: underline;" '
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
    municipio = _texto(dados.get("municipio"))
    carga_horaria = _texto(dados.get("carga_horaria"))
    funcao = _texto(dados.get("funcao"))
    codigo_funcao = _codigo_funcao(dados.get("codigo_funcao"))
    valores = {
        "nome_servidor": _html_revisao(_texto(dados.get("nome")), pendente=False),
        "cpf": _html_revisao(mascarar_cpf_sigla(dados.get("cpf")), pendente=False),
        "cargo": _html_revisao(_texto(dados.get("cargo_atual")), pendente=False),
        "lotacao": _html_revisao(_texto(dados.get("lotacao")), pendente=False),
        "jurisdicao_cre": _html_revisao(
            _jurisdicao_cre(dados.get("cre")),
            pendente=False,
        ),
        "funcao": (
            _html_revisao(funcao, pendente=False)
            if funcao
            else _html_revisao(FUNCAO_PARA_PREENCHER, pendente=True)
        ),
        "codigo_funcao": (
            _html_revisao(codigo_funcao, pendente=False)
            if codigo_funcao
            else _html_revisao(CODIGO_FUNCAO_PARA_PREENCHER, pendente=True)
        ),
        "municipio": _html_revisao(
            municipio or MUNICIPIO_PARA_PREENCHER,
            pendente=not bool(municipio),
        ),
        "carga_horaria": _html_revisao(
            carga_horaria or CARGA_HORARIA_PARA_PREENCHER,
            pendente=not bool(carga_horaria),
        ),
        "documento_cre": _html_revisao(nome_cre, pendente=False),
        "evento_cre": _html_evento_anexo(documento_cre, link_cre),
    }
    valores["data_base_consulta"] = _html_revisao(
        DATA_BASE_CONSULTA_PARA_PREENCHER,
        pendente=True,
    )
    valores["data_consulta"] = _html_revisao(
        DATA_CONSULTA_PARA_PREENCHER,
        pendente=True,
    )
    estado_ok = estado if isinstance(estado, dict) else {}
    for chave, numero in _numeros_eventos_gravados(estado_ok).items():
        documento = _consultar_documento_gravado(processo, vinculo_id, numero)
        link = documento["link"]
        valores[chave] = _html_evento_anexo(numero, link)
        if chave == "evento_anexo_gemos" and documento["data_inclusao"]:
            valores["data_base_consulta"] = _html_revisao(
                documento["data_inclusao"],
                pendente=False,
            )
            valores["data_consulta"] = _html_revisao(
                documento["data_inclusao"],
                pendente=False,
            )
    for chave in EVENTOS_GRAVADOS_CITADOS:
        if chave not in valores:
            valores[chave] = _html_revisao(EVENTO_PARA_PREENCHER, pendente=True)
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
        return _html_revisao(EVENTO_UNIDADE_PARA_PREENCHER, pendente=True)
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
    lotacoes_modulacao: Any = None,
    documento_cre_referencia: Any = None,
    documento_unidade: str | None = None,
    documento_unidade_link: str | None = None,
    conclusao_cre: str | None = None,
    periodo_requerimento_informado: Any = None,
    data_inicial_periodo: Any = None,
    data_final_periodo: Any = None,
    confirmacao_cre: str | None = None,
    fundamentos_divergencia_cre: Any = None,
    deficit_municipio: Any = None,
    contratos_temporarios: Any = None,
    deficit_cre: Any = None,
    solucao_absorcao: str | None = None,
    atribuicoes_servidor: Any = None,
    hipotese_comprometimento: str | None = None,
) -> list[dict[str, str]]:
    """
    Lê o template em Z: pelo modelo do select e pelo cargo, e devolve as quatro seções.
    Professor usa o relatório com análise técnica (uma hipótese de conclusão por modelo).
    Demais cargos: gera_contrato usa o modelo administrativo "compromete";
    nao_gera_contrato, o "não compromete".
    Exige documento_cre (número SEI).
    documento_cre_nome e documento_cre_link (opcionais) evitam consultar o SEI
    de novo quando o front já os obteve no validar_evento_documento.
    <INSERIR_QTD_AULAS> entra em gera_contrato e nos dois modelos de professor,
    com o inteiro já obtido no browser (inclusive 0). Sem número, o placeholder permanece.
    @evento_anexo_gemos@, @evento_despacho_suplic@ e @evento_requerimento@ viram
    [evento] pendente quando o evento não está gravado; demais @chave@ sobras
    viram [chave com espaços] pendente (o usuário não vê arroba).
    lotacoes_modulacao (lista de nomes da view, já obtida no browser) monta
    @lotacao_secundaria@ no modelo de professor; sem a lista, o trecho entre
    colchetes permanece para o analista.
    Nos dois tipos de despacho: documento_cre_referencia (numero, data_hora_geracao,
    unidade_geracao_sigla do validar) monta @referencia_documento_cre@;
    documento_unidade (opcional) vira @evento_unidade@; periodo_requerimento_informado
    e as datas montam @trecho_periodo_requerimento@.
    Só no modelo de professor: conclusao_cre (id de TEXTOS_CONCLUSAO_CRE) vira
    @conclusao_cre@; confirmacao_cre e fundamentos_divergencia_cre vêm do modal;
    deficit_municipio, contratos_temporarios e deficit_cre preenchem os três [Nº] do
    déficit; solucao_absorcao preenche a solução do modelo que não gera contrato.
    Risco e enquadramento saem do modelo escolhido. Sem o dado, volta o texto entre
    colchetes. Datas concedidas e componente saem de data_inicial_gozo,
    qtd_meses_concedido e habilitacao do estado do processo.
    Só no administrativo: nao_gera_contrato é deferir e gera_contrato é indeferir; essa
    decisão escolhe os trechos da análise e os parágrafos retirados, e
    exerce_cargo_comissao (dados do servidor) decide o parágrafo "Registre-se".
    atribuicoes_servidor (textos marcados no modal) preenche as atribuições, e
    hipotese_comprometimento (unipessoal, reducao_turno ou atribuicao_exclusiva)
    preenche a hipótese da conclusão do "compromete".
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
    lotacao_principal = _texto(dados.get("lotacao"))
    trecho_secundaria = _trecho_lotacao_secundaria(
        lotacao_principal,
        lotacoes_modulacao,
    )
    if not trecho_secundaria:
        valores["lotacao_secundaria"] = ""
    elif trecho_secundaria == TRECHO_LOTACAO_SECUNDARIA_PARA_PREENCHER:
        valores["lotacao_secundaria"] = _html_revisao(
            trecho_secundaria,
            pendente=True,
        )
    else:
        valores["lotacao_secundaria"] = _html_revisao(
            trecho_secundaria,
            pendente=False,
        )
    # Nome da série sem HTML (valores["documento_cre"] já vem marcado).
    nome_serie_cre = _texto(documento_cre_nome)
    if not nome_serie_cre:
        nome_serie_cre = _nome_serie_documento_cre(processo_txt, numero_cre)
    referencia = _referencia_documento_cre(
        nome_serie_cre,
        documento_cre_referencia,
    )
    valores["referencia_documento_cre"] = _html_revisao(
        referencia,
        pendente=referencia == REFERENCIA_DOCUMENTO_CRE_PARA_PREENCHER,
    )
    valores["evento_unidade"] = _evento_unidade(
        documento_unidade,
        documento_unidade_link,
    )
    trecho_periodo = _trecho_periodo_requerimento(
        periodo_requerimento_informado,
        data_inicial_periodo,
        data_final_periodo,
    )
    if not trecho_periodo:
        valores["trecho_periodo_requerimento"] = ""
    else:
        valores["trecho_periodo_requerimento"] = _html_revisao(
            trecho_periodo,
            pendente=trecho_periodo == TRECHO_PERIODO_REQUERIMENTO_PARA_PREENCHER,
        )
    if eh_professor:
        conclusao_escolhida = _texto(conclusao_cre)
        if conclusao_escolhida in TEXTOS_CONCLUSAO_CRE:
            valores["conclusao_cre"] = _html_revisao(
                TEXTOS_CONCLUSAO_CRE[conclusao_escolhida],
                pendente=False,
            )
        else:
            valores["conclusao_cre"] = _html_revisao(
                CONCLUSAO_CRE_PARA_PREENCHER,
                pendente=True,
            )
        valores.update(
            _valores_professor(
                modelo_escolhido,
                estado,
                confirmacao_cre=confirmacao_cre,
                fundamentos_divergencia_cre=fundamentos_divergencia_cre,
            )
        )
        # Regra do professor: gera contrato → havendo risco e não se enquadra;
        # não gera contrato → não havendo risco e se enquadra.
        gera_contrato = modelo_escolhido == MODELO_DESPACHO_GEMOS_GERA_CONTRATO
        corpo = _preencher_colchete(
            corpo,
            "[havendo/não havendo]",
            "havendo" if gera_contrato else "não havendo",
        )
        corpo = _preencher_colchete(
            corpo,
            "[enquadrando-se/não se enquadrando]",
            "não se enquadrando" if gera_contrato else "enquadrando-se",
        )
        corpo = _preencher_colchete(
            corpo,
            "[enquadrável/não enquadrável]",
            "não enquadrável" if gera_contrato else "enquadrável",
        )
        corpo = _preencher_colchete(
            corpo,
            "[descrever a solução: professor efetivo habilitado com carga horária "
            "disponível na própria unidade / complementação de modulação de efetivo "
            "do município / incidência do afastamento sobre período não letivo]",
            _texto(solucao_absorcao),
        )
        # Roda antes de _substituir_tokens: @evento_unidade@ vazio também vira [Nº]
        # e não pode receber o número do déficit.
        corpo = _preencher_colchete(
            corpo,
            "[Nº]",
            _inteiro_aulas(deficit_municipio),
            _inteiro_aulas(contratos_temporarios),
            _inteiro_aulas(deficit_cre),
        )
    else:
        # Regra do administrativo: "não compromete" é deferir e "compromete" é indeferir.
        deferir = modelo_escolhido == MODELO_DESPACHO_GEMOS_NAO_GERA_CONTRATO
        corpo = _preencher_colchete(corpo, "[são/não são]", "são" if deferir else "não são")
        corpo = _preencher_colchete(
            corpo,
            "[sendo possível/não sendo possível]",
            "sendo possível" if deferir else "não sendo possível",
        )
        corpo = _preencher_colchete(corpo, "[há/não há]", "há" if deferir else "não há")
        corpo = _preencher_colchete(
            corpo,
            "[coincide/não coincide]",
            "não coincide" if deferir else "coincide",
        )
        # Atribuições marcadas no modal; sem nenhuma, o colchete fica para o analista.
        corpo = _preencher_colchete(
            corpo,
            "[descrever objetivamente: secretaria escolar; alimentação dos sistemas de gestão; "
            "apoio administrativo educacional; preparo e distribuição da alimentação escolar; "
            "recursos humanos da Coordenação Regional; protocolo e instrução processual; etc.]",
            "; ".join(atribuicoes_servidor or []),
        )
        if deferir:
            # Ao deferir saem a projeção de prejuízo e o parágrafo da reposição.
            corpo = re.sub(
                r" Projeta-se, em consequência,.*?comunidade escolar\.",
                "",
                corpo,
                count=1,
            )
            corpo = re.sub(
                r"<p [^>]*>Quanto à viabilidade de reposição.*?</p>\s*",
                "",
                corpo,
                count=1,
                flags=re.DOTALL,
            )
        else:
            corpo = _preencher_colchete(corpo, "[é/não é]", "não é")
            # Hipótese da conclusão escolhida no modal. {DESCREVER} e {ATRIBUIÇÃO EXCLUSIVA}
            # seguem em âmbar intenso para o analista completar no texto.
            descrever = '<span class="lp-revisao-chave">{DESCREVER}</span>'
            atribuicao_exclusiva = '<span class="lp-revisao-chave">{ATRIBUIÇÃO EXCLUSIVA}</span>'
            hipotese = _texto(hipotese_comprometimento)
            trecho_hipotese = ""
            if hipotese == "unipessoal":
                trecho_hipotese = _html_revisao(
                    "o posto de trabalho é de caráter unipessoal, inexistindo na unidade "
                    "servidor apto a assumir as atribuições de",
                    pendente=False,
                ) + f" {descrever}"
            elif hipotese == "reducao_turno":
                trecho_hipotese = _html_revisao(
                    "o quadro de servidores sofrerá redução no turno",
                    pendente=False,
                )
            elif hipotese == "atribuicao_exclusiva":
                trecho_hipotese = _html_revisao(
                    "as atribuições abrangem",
                    pendente=False,
                ) + f" {atribuicao_exclusiva}"
            if trecho_hipotese:
                corpo = corpo.replace(
                    f'<span class="{CLASSE_REVISAO_PENDENTE}">[o posto de trabalho é de caráter '
                    "unipessoal, inexistindo na unidade servidor apto a assumir as atribuições de "
                    f"{descrever} / o quadro de servidores sofrerá redução no turno / "
                    f"as atribuições abrangem {atribuicao_exclusiva}]</span>",
                    trecho_hipotese,
                    1,
                )
        # "Sendo a hipótese" sai sempre. O "Registre-se" fica no mesmo parágrafo do template
        # e só permanece se o servidor exerce cargo em comissão; sem ele, sai o parágrafo.
        if dados.get("exerce_cargo_comissao"):
            corpo = re.sub(
                rf'<span class="{CLASSE_REVISAO_PENDENTE}">\[Sendo a hipótese.*?</span>\s*',
                "",
                corpo,
                count=1,
                flags=re.DOTALL,
            )
            corpo = re.sub(
                rf'<span class="{CLASSE_REVISAO_PENDENTE}">'
                r"\[(Registre-se, ainda,.*?) (\[foi/não foi\]) (.*?)\]</span>",
                lambda achado: (
                    f"{_html_revisao(achado[1], pendente=False)} "
                    f"{_html_revisao(achado[2], pendente=True)} "
                    f"{_html_revisao(achado[3], pendente=False)}"
                ),
                corpo,
                count=1,
                flags=re.DOTALL,
            )
        else:
            corpo = re.sub(
                rf'<p [^>]*><span class="{CLASSE_REVISAO_PENDENTE}">\[Sendo a hipótese.*?</p>\s*',
                "",
                corpo,
                count=1,
                flags=re.DOTALL,
            )
    enderecamento = _aplicar_qtd_aulas(_substituir_tokens(enderecamento, valores), aulas)
    corpo = _aplicar_qtd_aulas(_substituir_tokens(corpo, valores), aulas)
    return [
        {"Nome": "Endereçamento-assunto", "Conteudo": enderecamento},
        {"Nome": "Corpo do Texto", "Conteudo": corpo},
        {"Nome": "Data do Documento", "Conteudo": ""},
        {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""},
    ]
