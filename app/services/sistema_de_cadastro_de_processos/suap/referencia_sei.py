"""
Referências do SEI (link para um documento ou um processo) usadas no editor da apostila do SUAP.

Cada referência custa uma chamada ao webservice: o consultarDocumento já devolve o processo do documento, então
o link sai com os dois ids sem uma segunda consulta. A sei_api é chamada pela URL de produção, como no resto da
SUAP, porque o SEI só aceita o webservice a partir do servidor de produção.
"""
import logging
import re
from concurrent.futures import ThreadPoolExecutor

import requests

from app.config.requests import requests_session

# ======================================================================
# Constantes
# ======================================================================
URL_SEI_API = "https://sgdp.educacao.go.gov.br/api/sei_api"
URL_SEI = "http://sei.go.gov.br/sei/controlador.php"
ID_UNIDADE_SUAP = "6631"

# O nº de processo do SEI de Goiás tem 15 dígitos (ex.: 202200006019661) e o de documento, 8 ou 9
MIN_DIGITOS_PROCESSO = 11

# Consultas ao SEI em paralelo ao detalhar os documentos de um processo
MAX_CONSULTAS_SIMULTANEAS = 6

# ======================================================================
# Auxiliares gerais
# ======================================================================
class ReferenciaSeiErro(Exception):
    """Erro com a mensagem que a tela mostra; `status` é o código HTTP que a rota devolve."""

    def __init__(self, mensagem, status=502):
        super().__init__(mensagem)
        self.status = status


def _somente_digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def _link_sei(id_procedimento, id_documento=None):
    """Link do SEI no mesmo formato que o editor do SEI grava nos documentos."""
    link = f"{URL_SEI}?acao=procedimento_trabalhar&id_procedimento={id_procedimento}"
    return f"{link}&id_documento={id_documento}" if id_documento else link


def _post_sei_api(servico, payload, rotulo):
    """
    Chama a sei_api e devolve o `data` da resposta. `rotulo` é o que foi consultado ("documento 90530316"),
    para as mensagens. O SEI responde "não encontrado" no traceback do Fault: esse caso vira 404.
    """
    try:
        resposta = requests_session.post(f"{URL_SEI_API}/{servico}", json=payload, timeout=30)
    except requests.RequestException as erro:
        raise ReferenciaSeiErro(f"A API do SEI não respondeu à consulta do {rotulo}.") from erro

    try:
        corpo = resposta.json()
    except ValueError:
        corpo = {}

    if resposta.ok and corpo.get("status") == "success":
        return corpo.get("data")

    detalhe = str(corpo.get("traceback") or corpo.get("message") or resposta.text)
    if re.search(r"n[ãa]o encontrad", detalhe, re.IGNORECASE):
        raise ReferenciaSeiErro(f"O {rotulo} não foi encontrado no SEI.", status=404)

    logging.error(f"Erro ao consultar o {rotulo} no SEI ({resposta.status_code}): {detalhe}")
    raise ReferenciaSeiErro(f"Não foi possível consultar o {rotulo} no SEI.")

# ======================================================================
# Consulta de uma referência (documento ou processo)
# ======================================================================
def _consultar_processo(numero):
    data = _post_sei_api("consultar_procedimento", {
        "IdUnidade": ID_UNIDADE_SUAP,
        "ProtocoloProcedimento": numero,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "N",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N"
    }, f"processo {numero}") or {}

    id_procedimento = data.get("IdProcedimento")
    if not id_procedimento:
        raise ReferenciaSeiErro(f"O SEI não devolveu o id do processo {numero}.")

    tipo = (data.get("TipoProcedimento") or {}).get("Nome")
    return {
        "tipo": "processo",
        "protocolo": numero,
        "texto": data.get("ProcedimentoFormatado") or numero,
        "href": _link_sei(id_procedimento),
        "descricao": tipo or "Processo"
    }


def _consultar_documento(numero):
    data = _post_sei_api("consultar_documento", {
        "IdUnidade": ID_UNIDADE_SUAP,
        "ProtocoloDocumento": numero,
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAssinaturas": "N",
        "SinRetornarPublicacao": "N",
        "SinRetornarCampos": "N",
        "SinRetornarBlocos": "N"
    }, f"documento {numero}") or {}

    id_procedimento = data.get("IdProcedimento")
    id_documento = data.get("IdDocumento")
    if not id_procedimento or not id_documento:
        raise ReferenciaSeiErro(f"O SEI não devolveu os ids do documento {numero}.")

    # Descrição como na árvore do SEI: tipo do documento e número (ex.: "Portaria 1318")
    serie = (data.get("Serie") or {}).get("Nome")
    descricao = " ".join(str(parte) for parte in (serie, data.get("Numero")) if parte)
    return {
        "tipo": "documento",
        "protocolo": numero,
        "texto": data.get("DocumentoFormatado") or numero,
        "href": _link_sei(id_procedimento, id_documento),
        "descricao": descricao or "Documento",
        "processo": data.get("ProcedimentoFormatado")
    }


def consultar_referencia_sei(protocolo):
    """
    Devolve {tipo, protocolo, texto, href, descricao} de um nº de processo ou de documento do SEI.
    O tipo sai do tamanho do número, como no "Inserir link SEI" do editor do SEI, que aceita os dois.
    """
    numero = _somente_digitos(protocolo)
    if not numero:
        raise ReferenciaSeiErro("Informe o número do processo ou do documento.", status=400)

    if len(numero) >= MIN_DIGITOS_PROCESSO:
        return _consultar_processo(numero)
    return _consultar_documento(numero)

# ======================================================================
# Documentos de um processo (lista do editor)
# ======================================================================
def _detalhar_documento(numero):
    """Referência de um documento da lista; o que o SEI não deixa consultar fica de fora da lista."""
    try:
        return _consultar_documento(numero)
    except ReferenciaSeiErro as erro:
        logging.warning(f"Documento {numero} fora da lista de referências: {erro}")
        return None


def listar_documentos_processo_sei(processo):
    """Referências de todos os documentos do processo, na ordem em que foram incluídos (a da árvore do SEI)."""
    numero = _somente_digitos(processo)
    if not numero:
        raise ReferenciaSeiErro("Processo não informado.", status=400)

    protocolos = _post_sei_api("listar_documentos", {
        "IdUnidade": ID_UNIDADE_SUAP,
        "ProtocoloFormatado": numero,
        "DataInicial": "",
        "DataFinal": ""
    }, f"processo {numero}") or []

    numeros = sorted({_somente_digitos(p) for p in protocolos if _somente_digitos(p)}, key=int)
    if not numeros:
        return []

    with ThreadPoolExecutor(max_workers=MAX_CONSULTAS_SIMULTANEAS) as executor:
        documentos = list(executor.map(_detalhar_documento, numeros))

    return [documento for documento in documentos if documento]
