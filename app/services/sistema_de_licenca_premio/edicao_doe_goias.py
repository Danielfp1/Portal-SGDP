"""Consultas ao portal do DOE de Goiás: edição do dia e data da portaria."""

from __future__ import annotations

import logging
import re
from datetime import date
from typing import Any, Callable
from urllib.parse import quote

import requests

logger = logging.getLogger(__name__)

URL_EDICOES_DOE = (
    "https://diariooficial.abc.go.gov.br/apifront/portal/edicoes/"
    "edicoes_from_data/{data}.json"
)
URL_BUSCA_DOE = (
    "https://diariooficial.abc.go.gov.br/busca/busca/buscar/query/0"
    "/di:{data}/df:{data}/?1=1&q={termo}"
)
TIMEOUT_DOE_SEGUNDOS = 8

_DATA_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FRASE_PORTARIA = re.compile(
    r"PORTARIA\s+N[.º°oO]{0,3}\s*0*(\d+)\s*,\s*DE\s+(\d{1,2})\s+DE\s+"
    r"([A-Za-zÇÃÕÉÍÓÚÂÊÔçãõéíóúâêô]+)\s+DE\s+(\d{4})",
    re.IGNORECASE,
)
_MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "março": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}


def formatar_numero_edicao_doe(numero: int) -> str:
    """24873 vira 24.873, como impresso no caderno."""
    return f"{numero:,}".replace(",", ".")


def _data_iso_valida(valor: str) -> str:
    texto = valor.strip()
    if not _DATA_ISO.fullmatch(texto):
        return ""
    try:
        date.fromisoformat(texto)
    except ValueError:
        return ""
    return texto


def _numero_do_item(item: Any) -> int | None:
    if not isinstance(item, dict):
        return None
    numero = item.get("numero")
    if isinstance(numero, bool) or not isinstance(numero, int) or numero <= 0:
        return None
    return numero


def numero_edicao_na_resposta(payload: Any) -> str:
    """
    Número único do dia. Vazio quando a consulta não traz um só número.

    Suplementos do mesmo dia repetem o mesmo `numero`. Números diferentes
    no mesmo dia não escolhem um.
    """
    if not isinstance(payload, dict) or payload.get("erro"):
        return ""
    itens = payload.get("itens")
    if not isinstance(itens, list) or not itens:
        return ""
    numeros: set[int] = set()
    for item in itens:
        numero = _numero_do_item(item)
        if numero is None:
            return ""
        numeros.add(numero)
    if len(numeros) != 1:
        return ""
    return formatar_numero_edicao_doe(numeros.pop())


def _baixar_catalogo_doe(url: str) -> Any:
    resposta = requests.get(
        url,
        timeout=TIMEOUT_DOE_SEGUNDOS,
        headers={"Accept": "application/json"},
    )
    resposta.raise_for_status()
    return resposta.json()


def consultar_numero_edicao_doe(
    data_iso: str,
    buscar: Callable[[str], Any] | None = None,
) -> str:
    """
    Consulta o catálogo do DOE pela data. Falha de rede ou JSON volta vazio.

    A data precisa estar em YYYY-MM-DD. Sem edição nesse dia, volta vazio.
    """
    data = _data_iso_valida(data_iso)
    if not data:
        return ""
    obter = buscar or _baixar_catalogo_doe
    url = URL_EDICOES_DOE.format(data=data)
    try:
        payload = obter(url)
    except requests.RequestException:
        logger.warning("Consulta do DOE de Goiás falhou para %s", data)
        return ""
    except ValueError:
        logger.warning("Resposta do DOE de Goiás não é JSON para %s", data)
        return ""
    return numero_edicao_na_resposta(payload)


def numero_portaria(valor: str) -> str:
    """Primeiro grupo de dígitos. 3491/2026-GOIASPREV vira 3491."""
    achado = re.search(r"\d+", valor or "")
    if achado is None:
        return ""
    return str(int(achado.group(0)))


def _sem_marcacao(texto: str) -> str:
    return re.sub(r"<[^>]+>", "", texto)


def _data_por_extenso(dia: str, mes_nome: str, ano: str) -> str:
    mes = _MESES.get(mes_nome.casefold())
    if mes is None:
        return ""
    try:
        data = date(int(ano), mes, int(dia))
    except ValueError:
        return ""
    return data.strftime("%d/%m/%Y")


def data_portaria_nos_trechos(
    numero: str,
    processo: str,
    trechos: list[str],
) -> str:
    """
    DD/MM/AAAA da frase PORTARIA Nº n, DE … daquele número.

    Vazio se a data não for única. Com o processo no trecho, fica só esse trecho.
    Sem o processo em nenhum trecho, vale a data única do número.
    """
    alvo = numero_portaria(numero)
    if not alvo:
        return ""
    processo_digitos = re.sub(r"\D", "", processo or "")
    achados: list[tuple[str, str]] = []
    for trecho in trechos:
        limpo = _sem_marcacao(trecho)
        for frase in _FRASE_PORTARIA.finditer(limpo):
            if str(int(frase.group(1))) != alvo:
                continue
            data = _data_por_extenso(frase.group(2), frase.group(3), frase.group(4))
            if data:
                achados.append((data, limpo))
    if not achados:
        return ""
    datas = [data for data, _texto in achados]
    if processo_digitos:
        do_processo = [
            data
            for data, texto in achados
            if processo_digitos in re.sub(r"\D", "", texto)
        ]
        if do_processo:
            datas = do_processo
    if len(set(datas)) != 1:
        return ""
    return datas[0]


def trechos_da_busca_doe(payload: Any) -> list[str]:
    """Trechos em highlight.conteudo. Resposta sem hits volta vazia."""
    if not isinstance(payload, dict) or payload.get("error"):
        return []
    hits = payload.get("hits")
    if not isinstance(hits, dict):
        return []
    lista = hits.get("hits")
    if not isinstance(lista, list):
        return []
    trechos: list[str] = []
    for item in lista:
        if not isinstance(item, dict):
            continue
        destaque = item.get("highlight")
        if not isinstance(destaque, dict):
            continue
        conteudo = destaque.get("conteudo")
        if isinstance(conteudo, str) and conteudo.strip():
            trechos.append(conteudo)
        elif isinstance(conteudo, list):
            partes = [str(parte) for parte in conteudo if str(parte).strip()]
            if partes:
                trechos.append(" ".join(partes))
    return trechos


def consultar_data_portaria_doe(
    data_iso: str,
    portaria: str,
    processo: str = "",
    buscar: Callable[[str], Any] | None = None,
) -> str:
    """
    Busca a portaria no caderno da data de publicação.

    A data do ato sai da frase. Falha de rede, JSON ou data ambígua volta vazio.
    """
    data = _data_iso_valida(data_iso)
    numero = numero_portaria(portaria)
    if not data or not numero:
        return ""
    termo = quote(f'"PORTARIA Nº {numero}"', safe="")
    url = URL_BUSCA_DOE.format(data=data, termo=termo)
    obter = buscar or _baixar_catalogo_doe
    try:
        payload = obter(url)
    except requests.RequestException:
        logger.warning("Busca da portaria no DOE falhou para %s", data)
        return ""
    except ValueError:
        logger.warning("Resposta da busca do DOE não é JSON para %s", data)
        return ""
    return data_portaria_nos_trechos(numero, processo, trechos_da_busca_doe(payload))
