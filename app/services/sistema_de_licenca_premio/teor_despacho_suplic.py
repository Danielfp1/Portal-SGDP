"""Listas HTML do teor do despacho SUPLIC, no formato Access."""

from __future__ import annotations

import html
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any, Optional

from dateutil.relativedelta import relativedelta

from app.services.sistema_de_licenca_premio.utils import formatar_data_br

CLASSE_PARAGRAFO_LISTA = (
    '<p class="Texto_Justificado_Recuo_Primeira_Linha" '
    "style=\"font-family:'Times New Roman',Times,serif;font-size:12pt;\">"
)


def _parse_data(valor: Any) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if not texto:
        return None
    if len(texto) >= 10 and texto[4] == "-" and texto[7] == "-":
        try:
            return date.fromisoformat(texto[:10])
        except ValueError:
            return None
    if len(texto) >= 10 and texto[2] == "/" and texto[5] == "/":
        try:
            return datetime.strptime(texto[:10], "%d/%m/%Y").date()
        except ValueError:
            return None
    return None


def _somar_meses(inicio: date, meses: int) -> date:
    mes_idx = inicio.month - 1 + meses
    ano = inicio.year + mes_idx // 12
    mes = mes_idx % 12 + 1
    dia = min(inicio.day, monthrange(ano, mes)[1])
    return date(ano, mes, dia)


def _periodos_calendario(inicio: date, duracoes: list[int]) -> list[tuple[date, date]]:
    """Cada fatia termina no mesmo dia, somando os meses. A seguinte começa no dia seguinte."""
    periodos: list[tuple[date, date]] = []
    cursor = inicio
    for chunk in duracoes:
        fim = _somar_meses(cursor, chunk)
        periodos.append((cursor, fim))
        cursor = fim + timedelta(days=1)
    return periodos


def _sufixo_lista(indice: int, total: int) -> str:
    if total <= 0:
        return ""
    if indice == total - 1:
        return "."
    if indice == total - 2:
        return "; e"
    return ";"


def _paragrafo_item(texto: str, sufixo: str, *, revisao_concessorio: bool) -> str:
    """
    Item da lista. Sem `revisao_concessorio`, a saída é a de sempre (Times 12 pt).
    No concessório, Inter 11 pt e a classe azul só no intervalo de datas.
    """
    if not revisao_concessorio:
        return f"{CLASSE_PARAGRAFO_LISTA}- {texto}{sufixo}</p>"
    corpo = (
        f'<span class="lp-revisao-sistema">{html.escape(texto, quote=True)}</span>'
    )
    return (
        '<p class="Texto_Justificado_Recuo_Primeira_Linha" '
        "style=\"font-family:'Inter',sans-serif;font-weight:300;font-size:11pt;"
        'line-height:1.5;">'
        f"- {corpo}{sufixo}</p>"
    )


def html_lista_quinquenios(quinquenios: Any, *, revisao_concessorio: bool = False) -> str:
    """Lista de períodos aquisitivos (`inicio`/`fim`). Sem itens → string vazia."""
    if not isinstance(quinquenios, list):
        return ""
    linhas: list[tuple[str, str]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        inicio = formatar_data_br(item.get("inicio"))
        fim = formatar_data_br(item.get("fim"))
        if not inicio or not fim:
            continue
        linhas.append((inicio, fim))
    total = len(linhas)
    if total == 0:
        return ""
    partes: list[str] = []
    for indice, (inicio, fim) in enumerate(linhas):
        partes.append(
            _paragrafo_item(
                f"{inicio} a {fim}",
                _sufixo_lista(indice, total),
                revisao_concessorio=revisao_concessorio,
            )
        )
    return "".join(partes)


def html_lista_periodos(
    inicio_gozo: Any,
    qtd_meses: Any,
    *,
    revisao_concessorio: bool = False,
    quinquenios: Any = None,
) -> str:
    """
    Lista de gozo a partir de `inicio_gozo`.
    A primeira fatia fecha o quinquênio já aberto, quando houver.
    O fim da fatia é o mesmo dia, somando os meses. A seguinte começa no dia seguinte.
    Sem data ou sem meses → string vazia. Não usa datas aquisitivas.
    """
    inicio = _parse_data(inicio_gozo)
    if inicio is None:
        return ""
    periodos = _periodos_calendario(inicio, duracoes_periodos_gozo(qtd_meses, quinquenios))
    if not periodos:
        return ""

    total = len(periodos)
    partes: list[str] = []
    for indice, (ini, fim) in enumerate(periodos):
        texto = f"{ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        partes.append(
            _paragrafo_item(
                texto,
                _sufixo_lista(indice, total),
                revisao_concessorio=revisao_concessorio,
            )
        )
    return "".join(partes)


_EXTENSO_UNIDADES = (
    "zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
)
_EXTENSO_DEZ = (
    "dez", "onze", "doze", "treze", "quatorze", "quinze",
    "dezesseis", "dezessete", "dezoito", "dezenove",
)
_EXTENSO_DEZENAS = (
    "", "", "vinte", "trinta", "quarenta", "cinquenta",
    "sessenta", "setenta", "oitenta", "noventa",
)
_ORDINAL = {
    1: "1º", 2: "2º", 3: "3º", 4: "4º", 5: "5º",
    6: "6º", 7: "7º", 8: "8º", 9: "9º", 10: "10º",
}


def numero_extenso(valor: int) -> str:
    """Número por extenso até 99. Acima disso devolve o algarismo."""
    if valor < 0:
        return str(valor)
    if valor < 10:
        return _EXTENSO_UNIDADES[valor]
    if valor < 20:
        return _EXTENSO_DEZ[valor - 10]
    if valor < 100:
        dezena, unidade = divmod(valor, 10)
        if unidade == 0:
            return _EXTENSO_DEZENAS[dezena]
        return f"{_EXTENSO_DEZENAS[dezena]} e {_EXTENSO_UNIDADES[unidade]}"
    return str(valor)


def meses_concessao_extenso(meses: int) -> str:
    """`9 (nove) meses`. Um mês no singular, sem zero à esquerda."""
    if meses == 1:
        return "1 (um) mês"
    return f"{meses} ({numero_extenso(meses)}) meses"


def _ordinal(ordem: int) -> str:
    return _ORDINAL.get(ordem, f"{ordem}º")


def _juntar_pt(partes: list[str]) -> str:
    if not partes:
        return ""
    if len(partes) == 1:
        return partes[0]
    if len(partes) == 2:
        return f"{partes[0]} e {partes[1]}"
    return f"{', '.join(partes[:-1])} e {partes[-1]}"


def texto_ordinais_o(ordens: list[int]) -> str:
    """`o 3º, o 4º e o 5º`. Um só: `o 3º`."""
    return _juntar_pt([f"o {_ordinal(ordem)}" for ordem in ordens])


def trecho_periodos_aquisitivos(quantidade: int) -> str:
    """`desse período aquisitivo` ou `desses três períodos aquisitivos`."""
    if quantidade == 1:
        return "desse período aquisitivo"
    return f"desses {numero_extenso(quantidade)} períodos aquisitivos"


def palavra_quinquenio(quantidade: int) -> str:
    if quantidade == 1:
        return "quinquênio"
    return "quinquênios"


def trecho_restaram_quinquenios(quantidade: int) -> str:
    """Frase que introduz a lista. Um quinquênio fica no singular."""
    if quantidade == 1:
        return (
            "Restou, assim, regularmente implementado o seguinte quinquênio "
            "de efetivo exercício, pendente de fruição"
        )
    return (
        "Restaram, assim, regularmente implementados os seguintes quinquênios "
        "de efetivo exercício, todos pendentes de fruição"
    )


_TRECHO_SO_SUSPENSAO = (
    "verifica-se que os afastamentos registrados no curso dos períodos "
    "aquisitivos ora examinados mantiveram-se dentro dos limites legais, "
    "operando, quando existentes, mera suspensão da contagem, com o "
    "consequente deslocamento do termo final, sem que se configurasse "
    "qualquer hipótese de interrupção."
)
_TRECHO_SO_INTERRUPCAO = (
    "verifica-se que os afastamentos registrados no curso dos períodos "
    "aquisitivos ora examinados não mantiveram-se dentro dos limites legais, "
    "operando interrupção da contagem, com o consequente deslocamento do "
    "termo final."
)
_TRECHO_SUSPENSAO_E_INTERRUPCAO = (
    "verifica-se que os afastamentos registrados no curso dos períodos "
    "aquisitivos ora examinados não mantiveram-se dentro dos limites legais, "
    "operando suspensão e interrupção da contagem, com o consequente "
    "deslocamento do termo final."
)
_TRECHO_SEM_AFASTAMENTO = (
    "verifica-se que não houve afastamentos registrados no curso dos "
    "períodos aquisitivos ora examinados."
)


def _status_contem(status_q: Any, trecho: str) -> bool:
    return trecho in str(status_q or "").casefold()


def trecho_afastamentos_quinquenios(quinquenios: Any) -> str:
    """
    Miolo do parágrafo de premissas do concessório.
    Olha só quinquênio ainda não usufruído.
    """
    tem_suspensao = False
    tem_interrupcao = False
    if isinstance(quinquenios, list):
        for item in quinquenios:
            if not isinstance(item, dict) or item.get("usufruida"):
                continue
            if _status_contem(item.get("status_q"), "interrompido"):
                tem_interrupcao = True
            if _status_contem(item.get("status_q"), "suspenso"):
                tem_suspensao = True
    if tem_suspensao and tem_interrupcao:
        return _TRECHO_SUSPENSAO_E_INTERRUPCAO
    if tem_interrupcao:
        return _TRECHO_SO_INTERRUPCAO
    if tem_suspensao:
        return _TRECHO_SO_SUSPENSAO
    return _TRECHO_SEM_AFASTAMENTO


def trecho_referencia_quinquenios(ordens: list[int]) -> str:
    """`referente ao 3º quinquênio` ou `referentes ao 3º, ao 4º e ao 5º quinquênios`."""
    aos = _juntar_pt([f"ao {_ordinal(ordem)}" for ordem in ordens])
    if len(ordens) == 1:
        return f"referente {aos} quinquênio"
    return f"referentes {aos} quinquênios"


def _quinquenio_interrompido(status_q: Any) -> bool:
    return "interrompido" in str(status_q or "").casefold()


def _ordem_quinquenio_gozo(item: dict[str, Any]) -> Optional[int]:
    bruto = item.get("ordem", item.get("ordem_quinquenio"))
    try:
        return int(bruto)
    except (TypeError, ValueError):
        return None


def _meses_usufruidos_quinquenio(item: dict[str, Any]) -> int:
    try:
        return int(item.get("meses_usufruidos") or 0)
    except (TypeError, ValueError):
        return 0


def meses_para_fechar_quinquenio_aberto(quinquenios: Any) -> int:
    """
    Meses que faltam no quinquênio já aberto mais antigo.
    Zero quando nenhum quinquênio não interrompido e não usufruído tem 1 ou 2 meses.
    """
    if not isinstance(quinquenios, list):
        return 0
    escolhido: Optional[tuple[int, int]] = None
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        if item.get("usufruida"):
            continue
        if _quinquenio_interrompido(item.get("status_q")):
            continue
        meses = _meses_usufruidos_quinquenio(item)
        if meses not in (1, 2):
            continue
        ordem = _ordem_quinquenio_gozo(item)
        if ordem is None:
            continue
        if escolhido is None or ordem < escolhido[0]:
            escolhido = (ordem, 3 - meses)
    if escolhido is None:
        return 0
    return escolhido[1]


def _duracoes_blocos_de_tres(meses: int) -> list[int]:
    if meses <= 0:
        return []
    duracoes = [3] * (meses // 3)
    sobra = meses % 3
    if sobra:
        duracoes.append(sobra)
    return duracoes


def duracoes_periodos_gozo(qtd_meses: Any, quinquenios: Any = None) -> list[int]:
    """
    Fatias do gozo, em meses.
    A primeira fecha o quinquênio aberto e não passa da quantidade concedida.
    O restante segue em blocos de 3; o que não fecha 3 fica no fim.
    Sem quinquênio aberto, os blocos de 3 vêm primeiro e o resto fica no fim.
    """
    try:
        meses = int(qtd_meses or 0)
    except (TypeError, ValueError):
        meses = 0
    if meses <= 0:
        return []
    primeira = meses_para_fechar_quinquenio_aberto(quinquenios)
    if primeira <= 0:
        return _duracoes_blocos_de_tres(meses)
    primeira = min(primeira, meses)
    return [primeira, *_duracoes_blocos_de_tres(meses - primeira)]


def listar_quinquenios_pendentes(quinquenios: Any) -> list[dict[str, Any]]:
    """
    Quinquênios ainda não usufruídos e não interrompidos, com as duas datas.
    A lista do concessório novo cita só esses.
    """
    if not isinstance(quinquenios, list):
        return []
    pendentes: list[dict[str, Any]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        if item.get("usufruida"):
            continue
        if _quinquenio_interrompido(item.get("status_q")):
            continue
        inicio = formatar_data_br(item.get("inicio"))
        fim = formatar_data_br(item.get("fim"))
        if not inicio or not fim:
            continue
        try:
            ordem = int(item.get("ordem"))
        except (TypeError, ValueError):
            continue
        pendentes.append({"ordem": ordem, "inicio": inicio, "fim": fim})
    pendentes.sort(key=lambda item: item["ordem"])
    return pendentes


def _paragrafo_sei(miolo: str) -> str:
    return f'<p class="Texto_Justificado_Recuo_Primeira_Linha">{miolo}</p>'


def _sufixo_ponto(indice: int, total: int) -> str:
    if indice == total - 1:
        return "."
    return ";"


def html_lista_quinquenios_pendentes(pendentes: list[dict[str, Any]]) -> str:
    """`- 3º quinquênio: 20/05/2003 a 19/05/2008;` O último fecha com ponto."""
    total = len(pendentes)
    if total == 0:
        return ""
    partes: list[str] = []
    for indice, item in enumerate(pendentes):
        texto = (
            f"{_ordinal(item['ordem'])} quinquênio: {item['inicio']} a {item['fim']}"
        )
        miolo = (
            '- <span class="lp-revisao-sistema">'
            f"{html.escape(texto, quote=True)}</span>"
            f"{_sufixo_ponto(indice, total)}"
        )
        partes.append(_paragrafo_sei(miolo))
    return "".join(partes)


def html_lista_periodos_fruicao(
    inicio_gozo: Any,
    qtd_meses: Any,
    quinquenios: Any = None,
) -> str:
    """
    `de 04/01/2027 a 04/04/2027;` com a mesma conta de `html_lista_periodos`.
    Sem data ou sem meses → string vazia.
    """
    inicio = _parse_data(inicio_gozo)
    if inicio is None:
        return ""
    periodos = _periodos_calendario(inicio, duracoes_periodos_gozo(qtd_meses, quinquenios))
    if not periodos:
        return ""

    total = len(periodos)
    partes: list[str] = []
    for indice, (ini, fim) in enumerate(periodos):
        texto = f"de {ini.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        miolo = (
            '<span class="lp-revisao-sistema">'
            f"{html.escape(texto, quote=True)}</span>"
            f"{_sufixo_ponto(indice, total)}"
        )
        partes.append(_paragrafo_sei(miolo))
    return "".join(partes)


def trecho_quinquenios_interrompidos(ordinais: Any, evento_ficha: Any) -> str:
    """
    Oração da interrupção na prorrogação sem saldo.
    Sem ordinais → string vazia (não deixa 'sendo que o(s) quinquênio(s) foram interrompidos').
    """
    texto_ordinais = str(ordinais or "").strip()
    if not texto_ordinais:
        return ""
    ficha = str(evento_ficha or "").strip()
    return (
        f", sendo que o(s) {texto_ordinais} quinquênio(s) foram interrompidos "
        "por mais de 90 dias de Licenças médicas, conforme disciplina a Lei n° 13.910/01 "
        f"e ficha de análise evento&nbsp;{ficha}"
    )


def _quantidade_por_extenso(quantidade: int, singular: str, plural: str) -> str:
    if quantidade == 1:
        return f"1 (um) {singular}"
    return f"{quantidade} ({numero_extenso(quantidade)}) {plural}"


def contar_usufruidos(quinquenios: Any) -> int:
    """Quinquênios com a fruição marcada. Lista ausente devolve -1."""
    if not isinstance(quinquenios, list):
        return -1
    return sum(
        1
        for item in quinquenios
        if isinstance(item, dict) and item.get("usufruida")
    )


def listar_pendentes_prorrogacao(quinquenios: Any) -> list[dict[str, Any]]:
    """
    Pendentes do concessório, com os meses que ainda cabem no quinquênio.
    O filtro é o de `listar_quinquenios_pendentes`.
    """
    meses_por_ordem: dict[int, int] = {}
    if isinstance(quinquenios, list):
        for item in quinquenios:
            if not isinstance(item, dict):
                continue
            ordem = _ordem_quinquenio_gozo(item)
            if ordem is None:
                continue
            meses_por_ordem[ordem] = _meses_usufruidos_quinquenio(item)

    pendentes: list[dict[str, Any]] = []
    for item in listar_quinquenios_pendentes(quinquenios):
        usados = meses_por_ordem.get(item["ordem"], 0)
        restantes = 0 if usados >= 3 else 3 - usados
        pendentes.append({**item, "meses_restantes": restantes})
    return pendentes


def ordens_usufruidas(quinquenios: Any) -> Optional[list[int]]:
    """
    Ordinais dos quinquênios já usufruídos.
    None quando algum usufruído não tem ordem.
    """
    if not isinstance(quinquenios, list):
        return None
    ordens: list[int] = []
    for item in quinquenios:
        if not isinstance(item, dict) or not item.get("usufruida"):
            continue
        ordem = _ordem_quinquenio_gozo(item)
        if ordem is None:
            return None
        ordens.append(ordem)
    ordens.sort()
    return ordens


def repartir_lastro_prorrogacao(
    pendentes: list[dict[str, Any]],
    qtd_meses: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Consome os meses do mais antigo ao mais novo.
    Lastro é quem cedeu mês. Remanescente é quem ainda sobra mês.
    """
    a_consumir = qtd_meses
    lastro: list[dict[str, Any]] = []
    remanescentes: list[dict[str, Any]] = []
    for item in pendentes:
        sobra = int(item.get("meses_restantes") or 0)
        if a_consumir <= 0:
            if sobra > 0:
                remanescentes.append(item)
            continue
        toma = min(sobra, a_consumir)
        if toma > 0:
            lastro.append(item)
            a_consumir -= toma
        if sobra - toma > 0:
            remanescentes.append(item)
    return lastro, remanescentes


def texto_interregno_gozo(inicio_gozo: Any, qtd_meses: Any, quinquenios: Any = None) -> str:
    """
    Do primeiro dia da primeira fatia ao último dia da última.
    A conta das fatias é `duracoes_periodos_gozo`. Sem data ou sem meses, vazio.
    """
    inicio = _parse_data(inicio_gozo)
    if inicio is None:
        return ""
    periodos = _periodos_calendario(inicio, duracoes_periodos_gozo(qtd_meses, quinquenios))
    if not periodos:
        return ""
    return f"{periodos[0][0].strftime('%d/%m/%Y')} a {periodos[-1][1].strftime('%d/%m/%Y')}"


def frase_quantidade_quinquenios(quantidade: int) -> str:
    return _quantidade_por_extenso(quantidade, "quinquênio", "quinquênios")


def frase_implementados(quantidade: int) -> str:
    if quantidade == 1:
        return "1 (um) quinquênio implementado"
    return f"{quantidade} ({numero_extenso(quantidade)}) quinquênios implementados"


def frase_integralmente_usufruidos(quantidade: int) -> str:
    if quantidade == 1:
        return "1 (um) integralmente usufruído"
    return f"{quantidade} ({numero_extenso(quantidade)}) integralmente usufruídos"


def frase_ja_usufruidos(quantidade: int) -> str:
    if quantidade == 1:
        return "1 (um) já usufruído"
    return f"{quantidade} ({numero_extenso(quantidade)}) já usufruídos"


def frase_ainda_nao_concedidos(quantidade: int) -> str:
    if quantidade == 1:
        return "1 (um) adquirido e ainda não concedido"
    return (
        f"{quantidade} ({numero_extenso(quantidade)}) adquiridos "
        "e ainda não concedidos"
    )


def frase_correspondente_meses(meses: int) -> str:
    extenso = meses_concessao_extenso(meses)
    if meses == 1:
        return f"correspondente a {extenso}"
    return f"correspondentes a {extenso}"


def frase_ordinal_periodo(ordens: list[int]) -> str:
    """`ao 4º período aquisitivo` ou `aos 4º e 5º períodos aquisitivos`."""
    if not ordens:
        return ""
    numeros = [_ordinal(ordem) for ordem in ordens]
    if len(numeros) == 1:
        return f"ao {numeros[0]} período aquisitivo"
    return f"aos {_juntar_pt(numeros)} períodos aquisitivos"


def frase_remanescentes_agora(pendentes: list[dict[str, Any]]) -> str:
    if not pendentes:
        return "remanescendo 0 (zero) períodos adquiridos e não concedidos"
    partes = [
        f"o {_ordinal(item['ordem'])} (de {item['inicio']} a {item['fim']})"
        for item in pendentes
    ]
    lista = _juntar_pt(partes)
    if len(pendentes) == 1:
        return f"remanescendo adquirido e não concedido {lista}"
    return f"remanescendo adquiridos e não concedidos {lista}"


def _juntar_periodos_lastro(partes: list[str]) -> str:
    if len(partes) == 1:
        return partes[0]
    return f"{', '.join(partes[:-1])}, e {partes[-1]}"


def frase_lastro(lastro: list[dict[str, Any]]) -> str:
    """`lastreado no 4º período aquisitivo, implementado em 19/05/2008`."""
    if not lastro:
        return ""
    partes = [
        (
            f"no {_ordinal(item['ordem'])} período aquisitivo, "
            f"implementado em {item['fim']}"
        )
        for item in lastro
    ]
    nucleo = _juntar_periodos_lastro(partes)
    if len(lastro) == 1:
        return f"lastreado {nucleo}"
    return f"lastreados {nucleo}"


def frase_lastro_curto(lastro: list[dict[str, Any]]) -> str:
    """`lastreada no 4º período aquisitivo`."""
    if not lastro:
        return ""
    numeros = [_ordinal(item["ordem"]) for item in lastro]
    if len(numeros) == 1:
        return f"lastreada no {numeros[0]} período aquisitivo"
    return f"lastreada nos {_juntar_pt(numeros)} períodos aquisitivos"


def frase_saldo_apos(remanescentes: list[dict[str, Any]]) -> str:
    quantidade = len(remanescentes)
    if quantidade == 0:
        return "não remanescendo período adquirido e não concedido"
    if quantidade == 1:
        return "remanescendo 1 (um) período adquirido e não concedido"
    return (
        f"remanescendo {quantidade} ({numero_extenso(quantidade)}) "
        "períodos adquiridos e não concedidos"
    )


def contas_texto_prorrogacao(
    quinquenios: Any,
    meses_estoque: Any,
    inicio_gozo: Any,
    meses_concessao: Any,
) -> dict[str, str]:
    """
    Frases azuis do concessório de prorrogação.
    String vazia é o lugar do colchete, quando o dado falta.
    """
    vazio = {
        "qtd_quinquenios": "",
        "qtd_implementados": "",
        "trecho_usufruidos": "",
        "ja_usufruidos": "",
        "ainda_nao_concedidos": "",
        "trecho_remanescentes_agora": "",
        "ordinal_gozo_curso": "",
        "trecho_meses_estoque": "",
        "interregno_prorrogacao": "",
        "trecho_meses_prorrogacao": "",
        "trecho_lastro": "",
        "trecho_lastro_curto": "",
        "trecho_saldo_apos": "",
    }
    if not isinstance(quinquenios, list):
        vazio["trecho_meses_estoque"] = _frase_meses_estoque(meses_estoque)
        return vazio

    usufruidos = contar_usufruidos(quinquenios)
    pendentes = listar_pendentes_prorrogacao(quinquenios)
    implementados = usufruidos + len(pendentes)
    frases = {
        "qtd_quinquenios": frase_quantidade_quinquenios(implementados),
        "qtd_implementados": frase_implementados(implementados),
        "trecho_usufruidos": frase_integralmente_usufruidos(usufruidos),
        "ja_usufruidos": frase_ja_usufruidos(usufruidos),
        "ainda_nao_concedidos": frase_ainda_nao_concedidos(len(pendentes)),
        "trecho_remanescentes_agora": frase_remanescentes_agora(pendentes),
        "ordinal_gozo_curso": _frase_ordinal_gozo(ordens_usufruidas(quinquenios)),
        "trecho_meses_estoque": _frase_meses_estoque(meses_estoque),
    }
    frases.update(_frases_extensao_prorrogacao(
        quinquenios, pendentes, inicio_gozo, meses_concessao,
    ))
    return frases


def _frase_meses_ja_usufruidos(meses: int) -> str:
    """`2 (dois) meses já usufruídos`. Um mês fica no singular."""
    if meses == 1:
        return "1 (um) mês já usufruído"
    return f"{meses} ({numero_extenso(meses)}) meses já usufruídos"


def _situacao_discriminacao_quinquenio(item: dict[str, Any]) -> str:
    """
    Oração da discriminação de um quinquênio.
    Vazia quando o status não cabe na tabela do concessório de prorrogação.
    """
    status = str(item.get("status_q") or "").casefold()
    if "interrompido" in status:
        return "interrompido"
    if item.get("usufruida"):
        return "integralmente usufruído"
    meses = _meses_usufruidos_quinquenio(item)
    com_meses = meses in (1, 2)
    if "suspens" in status:
        if com_meses:
            return f"com suspensão da contagem e {_frase_meses_ja_usufruidos(meses)}"
        return "com suspensão da contagem, adquirido e não usufruído"
    if "adquirido" in status:
        if com_meses:
            return f"adquirido e não usufruído, com {_frase_meses_ja_usufruidos(meses)}"
        return "adquirido e não usufruído"
    return ""


def texto_discriminacao_quinquenios(quinquenios: Any) -> str:
    """
    Discriminação na ordem do quinquênio, separada por ponto e vírgula.
    Sem item completo, string vazia — o colchete fica no HTML.
    """
    if not isinstance(quinquenios, list):
        return ""
    itens: list[tuple[int, str]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        ordem = _ordem_quinquenio_gozo(item)
        if ordem is None:
            continue
        inicio = formatar_data_br(item.get("inicio"))
        fim = formatar_data_br(item.get("fim"))
        situacao = _situacao_discriminacao_quinquenio(item)
        if not inicio or not fim or not situacao:
            continue
        if len(inicio) != 10 or inicio[2] != "/" or len(fim) != 10 or fim[2] != "/":
            continue
        itens.append((ordem, f"o {_ordinal(ordem)}, de {inicio} a {fim}, {situacao}"))
    itens.sort(key=lambda par: par[0])
    return "; ".join(texto for _ordem, texto in itens)


def _quinquenio_implementado_aposentadoria(item: dict[str, Any]) -> bool:
    """Usufruído ou adquirido, inclusive suspenso já adquirido. Interrompido fica de fora."""
    if _quinquenio_interrompido(item.get("status_q")):
        return False
    if item.get("usufruida"):
        return True
    return "adquirido" in str(item.get("status_q") or "").casefold()


def _frase_quinquenios_contados(quantidade: int) -> str:
    """Número por extenso. Um fica no singular; zero e o restante, no plural."""
    if quantidade == 1:
        return "1 (um) quinquênio"
    return f"{quantidade} ({numero_extenso(quantidade)}) quinquênios"


def _frase_integralmente_usufruidos_perda(quantidade: int) -> str:
    """Oração dos quais. Zero devolve string vazia para a oração sair."""
    if quantidade <= 0:
        return ""
    if quantidade == 1:
        return ", dos quais 1 (um) integralmente usufruído"
    return (
        f", dos quais {quantidade} ({numero_extenso(quantidade)}) "
        "integralmente usufruídos"
    )


def _frase_remanescente_perda(meses: int) -> str:
    """Meses ainda não gozados. Zero é a palavra nenhum, sem travar o incluir."""
    if meses <= 0:
        return "nenhum"
    if meses == 1:
        return "1 (um) mês de afastamento remunerado"
    return f"{meses} ({numero_extenso(meses)}) meses de afastamento remunerado"


def _meses_remanescentes_quinquenio(item: dict[str, Any]) -> int:
    """3 menos o que já foi gozado. Usufruto integral não deixa saldo."""
    if item.get("usufruida"):
        return 0
    meses = _meses_usufruidos_quinquenio(item)
    if meses < 0:
        meses = 0
    if meses > 3:
        meses = 3
    return 3 - meses


def _quinquenio_usufruido_integral(item: Any) -> bool:
    """Licença-prêmio inteira. Interrompido e mês parcial ficam de fora."""
    if not isinstance(item, dict):
        return False
    if _quinquenio_interrompido(item.get("status_q")):
        return False
    return bool(item.get("usufruida"))


def frase_periodos_usufruidos_perda(quinquenios: Any) -> str:
    """
    Períodos usufruídos e os meses correspondentes (3 por período).

    Zero escreve nenhum. O mês parcial não entra.
    """
    quantidade = 0
    if isinstance(quinquenios, list):
        quantidade = sum(1 for item in quinquenios if _quinquenio_usufruido_integral(item))
    if quantidade == 0:
        return "nenhum período, correspondente a nenhum mês de afastamento remunerado,"
    meses = quantidade * 3
    if quantidade == 1:
        return (
            "1 (um) período, correspondente a "
            f"{meses_concessao_extenso(meses)} de afastamento remunerado,"
        )
    return (
        f"{quantidade} ({numero_extenso(quantidade)}) períodos, correspondentes a "
        f"{meses_concessao_extenso(meses)} de afastamento remunerado,"
    )


def _situacao_topico_perda(item: dict[str, Any]) -> str:
    """
    Integral, parcial, não usufruído ou interrompido.

    Parcial é 1 ou 2 meses. Zero meses, sem interrupção, é não usufruído.
    Status fora da conta não entra na lista.
    """
    if _quinquenio_interrompido(item.get("status_q")):
        return "interrompido"
    meses = _meses_usufruidos_quinquenio(item)
    if item.get("usufruida") or meses >= 3:
        return "integralmente usufruído"
    status = str(item.get("status_q") or "").casefold()
    if "adquirido" not in status and "suspens" not in status:
        return ""
    if meses in (1, 2):
        return "parcialmente usufruído"
    return "não usufruído"


def html_lista_discriminacao_perda(quinquenios: Any) -> str:
    """
    Tópicos do quinquênio, no mesmo desenho da lista do concessório.

    Sem item completo, string vazia — o colchete fica no HTML.
    """
    if not isinstance(quinquenios, list):
        return ""
    linhas: list[tuple[int, str]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            continue
        ordem = _ordem_quinquenio_gozo(item)
        if ordem is None:
            continue
        inicio = formatar_data_br(item.get("inicio"))
        fim = formatar_data_br(item.get("fim"))
        situacao = _situacao_topico_perda(item)
        if not inicio or not fim or not situacao:
            continue
        if len(inicio) != 10 or inicio[2] != "/" or len(fim) != 10 or fim[2] != "/":
            continue
        linhas.append((ordem, f"o {_ordinal(ordem)}, de {inicio} a {fim}, {situacao}"))
    linhas.sort(key=lambda par: par[0])
    total = len(linhas)
    if total == 0:
        return ""
    partes: list[str] = []
    for indice, (_ordem, texto) in enumerate(linhas):
        miolo = (
            '<span class="lp-revisao-sistema">'
            f"{html.escape(texto, quote=True)}</span>"
        )
        partes.append(
            '<p class="Texto_Justificado_Recuo_Primeira_Linha">'
            f"- {miolo}{_sufixo_lista(indice, total)}</p>"
        )
    return "".join(partes)


def fecho_conta_perda_objeto(trecho_usufruidos: str, remanescente: str) -> str:
    """Fecha a lista: dos quais, quando houver, e o remanescente."""
    if trecho_usufruidos.startswith(", "):
        return f"{trecho_usufruidos[2:]}, remanescendo {remanescente}."
    return f"Remanescendo {remanescente}."


def contas_texto_perda_objeto(quinquenios: Any) -> dict[str, str]:
    """
    Conta da minuta de perda de objeto por aposentadoria.

    Soma usufruído por completo e adquirido ainda não usufruído.
    Interrompido não entra. Remanescente é a soma de 3 menos os meses já gozados.
    """
    implementados = 0
    integrais = 0
    remanescente = 0
    if isinstance(quinquenios, list):
        for item in quinquenios:
            if not isinstance(item, dict):
                continue
            if not _quinquenio_implementado_aposentadoria(item):
                continue
            implementados += 1
            integrais += 1 if item.get("usufruida") else 0
            remanescente += _meses_remanescentes_quinquenio(item)
    return {
        "conta_implementados": _frase_quinquenios_contados(implementados),
        "trecho_usufruidos": _frase_integralmente_usufruidos_perda(integrais),
        "conta_remanescente": _frase_remanescente_perda(remanescente),
    }


def _frase_ordinal_gozo(ordens: Optional[list[int]]) -> str:
    if not ordens:
        return ""
    return frase_ordinal_periodo(ordens)


def _frase_meses_estoque(meses_estoque: Any) -> str:
    if meses_estoque is None or meses_estoque == "":
        return ""
    try:
        meses = int(meses_estoque)
    except (TypeError, ValueError):
        return ""
    if meses < 0:
        return ""
    return frase_correspondente_meses(meses)


def _data_br_estrita(valor: Any) -> str:
    """DD/MM/AAAA. Outro formato volta vazio para o colchete ficar."""
    bruto = formatar_data_br(valor)
    if len(bruto) == 10 and bruto[2] == "/" and bruto[5] == "/":
        return bruto
    return ""


def _itens_usufruiu_todas(quinquenios: Any) -> Optional[list[dict[str, Any]]]:
    """
    Quinquênios com ordem e as duas datas.
    None se a lista faltar ou algum item vier incompleto — o relato não mente por omissão.
    """
    if not isinstance(quinquenios, list) or not quinquenios:
        return None
    itens: list[dict[str, Any]] = []
    for item in quinquenios:
        if not isinstance(item, dict):
            return None
        ordem = _ordem_quinquenio_gozo(item)
        inicio = _data_br_estrita(item.get("inicio"))
        fim = _data_br_estrita(item.get("fim"))
        if ordem is None or not inicio or not fim:
            return None
        status = str(item.get("status_q") or "")
        itens.append({
            "ordem": ordem,
            "inicio": inicio,
            "fim": fim,
            "usufruida": bool(item.get("usufruida")),
            "interrompido": _quinquenio_interrompido(status),
            "suspenso": "suspens" in status.casefold(),
            "sigla": _sigla_afastamento(item.get("justificativa")),
        })
    itens.sort(key=lambda atual: atual["ordem"])
    return itens


def _clausula_usufruidos_relato(itens: list[dict[str, Any]]) -> str:
    nucleos = [
        (
            f"o {_ordinal(item['ordem'])} quinquênio, apurado entre "
            f"{item['inicio']} e {item['fim']}"
        )
        for item in itens
    ]
    if len(itens) == 1:
        frase = f"foi implementado e integralmente usufruído {nucleos[0]}"
    else:
        frase = "foram implementados e integralmente usufruídos " + _juntar_pt(nucleos)
    if not all(item["suspenso"] for item in itens):
        return frase
    if len(itens) == 1:
        return frase + ", com deslocamento do termo final em razão de suspensão da contagem"
    if len(itens) == 2:
        return frase + ", ambos com deslocamento do termo final em razão de suspensão da contagem"
    return frase + ", todos com deslocamento do termo final em razão de suspensão da contagem"


def _clausula_interrompidos_relato(itens: list[dict[str, Any]]) -> str:
    inicios = _juntar_pt([f"em {item['inicio']}" for item in itens])
    if len(itens) == 1:
        return f"o período aquisitivo subsequente, iniciado {inicios}, foi interrompido"
    return f"os períodos aquisitivos subsequentes, iniciados {inicios}, foram interrompidos"


def _fecho_pendentes_relato(pendentes: list[dict[str, Any]]) -> str:
    if not pendentes:
        return "inexistindo quinquênio adquirido e pendente de fruição"
    ordens = texto_ordinais_o([item["ordem"] for item in pendentes])
    if len(pendentes) == 1:
        return f"remanescendo {ordens} quinquênio adquirido e pendente de fruição"
    return f"remanescendo {ordens} quinquênios adquiridos e pendentes de fruição"


def _relato_usufruiu_todas(itens: list[dict[str, Any]]) -> str:
    usufruidos = [item for item in itens if item["usufruida"]]
    interrompidos = [
        item for item in itens if item["interrompido"] and not item["usufruida"]
    ]
    pendentes = [
        item for item in itens if not item["usufruida"] and not item["interrompido"]
    ]
    if not usufruidos and not interrompidos:
        return ""
    partes: list[str] = []
    if usufruidos:
        partes.append(_clausula_usufruidos_relato(usufruidos))
    if interrompidos:
        partes.append(_clausula_interrompidos_relato(interrompidos))
    if len(partes) == 1:
        nucleo = partes[0]
    else:
        nucleo = f"{partes[0]}, ao passo que {partes[1]}"
    return f"{nucleo}, {_fecho_pendentes_relato(pendentes)}"


def _frase_periodo_usufruido(item: dict[str, Any]) -> str:
    base = (
        f"no {_ordinal(item['ordem'])} período aquisitivo, iniciado em {item['inicio']}"
    )
    if not item["suspenso"]:
        return f"{base}, o quinquênio restou implementado em {item['fim']}"
    return (
        f"{base}, os afastamentos mantiveram-se nos limites que autorizam apenas "
        f"a suspensão, deslocando o termo final para {item['fim']} - daí o registro "
        'de período "suspenso - adquirido" na ficha de análise'
    )


def _aplicacao_interrompidos(itens: list[dict[str, Any]]) -> str:
    if not itens:
        return ""
    frases = [
        (
            f"No período aquisitivo iniciado em {item['inicio']}, a contagem foi "
            f"interrompida, com termo em {item['fim']}."
        )
        for item in itens
    ]
    if len(itens) == 1:
        fecho = (
            "Esse período não chegou, portanto, a ser implementado, inexistindo, "
            "quanto a ele, direito adquirido à licença-prêmio."
        )
    else:
        fecho = (
            "Nenhum desses períodos chegou, portanto, a ser implementado, inexistindo, "
            "quanto a eles, direito adquirido à licença-prêmio."
        )
    return (
        "Situação diversa verifica-se quanto aos períodos subsequentes. "
        + " ".join(frases)
        + " "
        + fecho
    )


def _conta_implementados_usufruidos(quantidade: int) -> str:
    if quantidade == 1:
        return "1 (um) quinquênio implementado e integralmente usufruído"
    return (
        f"{quantidade} ({numero_extenso(quantidade)}) quinquênios implementados "
        "e integralmente usufruídos"
    )


def _conta_pendente_gozo(quantidade: int) -> str:
    """Zero nesta frase é 'nenhum', como na minuta. Os demais números saem por extenso."""
    if quantidade == 0:
        return "nenhum quinquênio adquirido pendente de gozo"
    if quantidade == 1:
        return "1 (um) quinquênio adquirido pendente de gozo"
    return (
        f"{quantidade} ({numero_extenso(quantidade)}) quinquênios adquiridos "
        "pendentes de gozo"
    )


def _fechamento_usufruidos(quantidade: int, meses: str) -> str:
    if quantidade <= 0:
        return ""
    if quantidade == 1:
        nucleo = "O período foi adquirido e integralmente usufruído"
        liga = "correspondendo a"
    elif quantidade == 2:
        nucleo = "Ambos os períodos foram adquiridos e integralmente usufruídos"
        liga = "correspondendo aos"
    else:
        nucleo = "Esses períodos foram adquiridos e integralmente usufruídos"
        liga = "correspondendo aos"
    if not meses:
        return nucleo
    return f"{nucleo}, {liga} {meses} de licença-prêmio"


def _ordinais_quinquenios(ordens: list[int]) -> str:
    if not ordens:
        return ""
    nucleo = texto_ordinais_o(ordens)
    if len(ordens) == 1:
        return f"{nucleo} quinquênio"
    return f"{nucleo} quinquênios"


def _periodos_iniciados(itens: list[dict[str, Any]]) -> str:
    if not itens:
        return ""
    inicios = _juntar_pt([f"em {item['inicio']}" for item in itens])
    if len(itens) == 1:
        return f"o período aquisitivo iniciado {inicios}"
    return f"os períodos aquisitivos iniciados {inicios}"


_NOMES_AFASTAMENTO = {
    "LMA": "licença para tratamento da própria saúde",
    "LMB": "licença por motivo de doença em pessoa da família",
    "LIP": "licença para tratar de interesses particulares",
    "LAC": "licença por afastamento de cônjuge",
    "DISP": "disposição",
    "CESS": "cessão",
    "MAND": "afastamento para exercício de mandato eletivo",
}
_MEDICAS = frozenset({"LMA", "LMB"})
_MARCO_EXTINCAO_LP = date(2020, 4, 28)


def _sigla_afastamento(texto: Any) -> str:
    """Primeira sigla conhecida da justificativa. O resto do texto não entra na frase."""
    bruto = str(texto or "").strip()
    if not bruto:
        return ""
    partes = bruto.split("|", 1)[0].strip().split()
    if not partes:
        return ""
    sigla = partes[0].upper()
    if sigla in _NOMES_AFASTAMENTO:
        return sigla
    return ""


def _com_afastamento(item: dict[str, Any]) -> bool:
    if item["suspenso"]:
        return True
    return bool(item["interrompido"] and not item["usufruida"])


def _frase_suspensao(item: dict[str, Any]) -> str:
    base = f"No período aquisitivo iniciado em {item['inicio']}"
    if item["sigla"] == "LMA":
        return (
            f"{base}, a licença para tratamento da própria saúde manteve-se dentro "
            f"do limite legal de 90 (noventa) dias, deslocando o termo final para {item['fim']}."
        )
    if item["sigla"] == "LMB":
        return (
            f"{base}, a licença por motivo de doença em pessoa da família manteve-se "
            f"dentro do limite legal de 60 (sessenta) dias, deslocando o termo final "
            f"para {item['fim']}."
        )
    if item["sigla"]:
        nome = _NOMES_AFASTAMENTO[item["sigla"]]
        return (
            f"{base}, houve {nome} dentro do limite que autoriza apenas a suspensão, "
            f"deslocando o termo final para {item['fim']}."
        )
    return (
        f"{base}, os afastamentos mantiveram-se dentro dos limites que autorizam "
        f"apenas a suspensão, deslocando o termo final para {item['fim']}."
    )


def _frase_interrupcao(item: dict[str, Any]) -> str:
    nome = _NOMES_AFASTAMENTO.get(item["sigla"], "")
    if not nome:
        return ""
    base = f"No período aquisitivo iniciado em {item['inicio']}, houve {nome}"
    if item["sigla"] == "LMA":
        return (
            f"{base} que ultrapassou o limite legal de 90 (noventa) dias, "
            f"com termo em {item['fim']}."
        )
    if item["sigla"] == "LMB":
        return (
            f"{base} que ultrapassou o limite legal de 60 (sessenta) dias, "
            f"com termo em {item['fim']}."
        )
    return f"{base}, o que interrompeu a contagem, com termo em {item['fim']}."


def _quadro_afastamentos(itens: list[dict[str, Any]]) -> dict[str, str]:
    """
    Descreve suspensão e interrupção quando a ficha tem o fato.
    Sem esses períodos, o parágrafo sai. Sem a sigla da interrupção, o colchete fica.
    """
    alvos = [item for item in itens if _com_afastamento(item)]
    if not alvos:
        return {"afastamentos": "nao", "descricao_afastamentos": ""}
    frases: list[str] = []
    incompleto = False
    for item in alvos:
        if item["interrompido"] and not item["usufruida"]:
            frase = _frase_interrupcao(item)
            if not frase:
                incompleto = True
                continue
            frases.append(frase)
            continue
        frases.append(_frase_suspensao(item))
    if incompleto:
        return {"afastamentos": "incompleto", "descricao_afastamentos": " ".join(frases)}
    return {"afastamentos": "texto", "descricao_afastamentos": " ".join(frases)}


def _modo_legitimidade(itens: list[dict[str, Any]]) -> str:
    """
    A frase das licenças médicas só cabe quando toda suspensão ou interrupção é LMA ou LMB.
    Outro tipo, mistura ou sigla ausente tiram o parêntese.
    """
    alvos = [item for item in itens if _com_afastamento(item)]
    if not alvos:
        return "nao"
    siglas = [item["sigla"] for item in alvos]
    if any(not sigla for sigla in siglas):
        return "vermelho"
    conjunto = set(siglas)
    if conjunto <= _MEDICAS:
        return "medica"
    if conjunto.isdisjoint(_MEDICAS):
        return "nao"
    return "vermelho"


def _rotulo_motivo(sigla: str, quantidade: int) -> str:
    if sigla == "LMA":
        nucleo = (
            "licença para tratamento da própria saúde"
            if quantidade == 1
            else "licenças para tratamento da própria saúde"
        )
        ajuste = "superior" if quantidade == 1 else "superiores"
        return f"{nucleo} {ajuste} ao limite legal de 90 (noventa) dias"
    if sigla == "LMB":
        nucleo = (
            "licença por motivo de doença em pessoa da família"
            if quantidade == 1
            else "licenças por motivo de doença em pessoa da família"
        )
        ajuste = "superior" if quantidade == 1 else "superiores"
        return f"{nucleo} {ajuste} ao limite legal de 60 (sessenta) dias"
    return _NOMES_AFASTAMENTO[sigla]


def _motivo_interrupcao(itens: list[dict[str, Any]]) -> str:
    """Vazio quando não houve interrupção ou quando alguma sigla não está na ficha."""
    alvos = [item for item in itens if item["interrompido"] and not item["usufruida"]]
    if not alvos:
        return ""
    siglas = [item["sigla"] for item in alvos]
    if any(not sigla for sigla in siglas):
        return ""
    partes = [
        _rotulo_motivo(sigla, siglas.count(sigla))
        for sigla in dict.fromkeys(siglas)
    ]
    return _juntar_pt(partes)


def _reinicio_usufruiu(itens: list[dict[str, Any]]) -> tuple[str, str]:
    """
    Data em que a última interrupção reabriu a contagem, se ela não fechava antes de 28/04/2020.
    Sem interrupção, ou se um período posterior fechou antes da lei, o trecho sai.
    """
    interrompidos = [item for item in itens if item["interrompido"] and not item["usufruida"]]
    if not interrompidos:
        return "nao", ""
    ultimo = max(interrompidos, key=lambda item: item["ordem"])
    fim = _parse_data(ultimo["fim"])
    if fim is None:
        return "vermelho", ""
    reinicio = fim + timedelta(days=1)
    if reinicio < _MARCO_EXTINCAO_LP:
        termo = reinicio + relativedelta(years=5)
        if termo < _MARCO_EXTINCAO_LP:
            return "nao", ""
        for item in itens:
            if item["ordem"] <= ultimo["ordem"] or item["interrompido"]:
                continue
            inicio = _parse_data(item["inicio"])
            fim_item = _parse_data(item["fim"])
            if inicio and fim_item and inicio >= reinicio and fim_item < _MARCO_EXTINCAO_LP:
                return "nao", ""
    return "data", reinicio.strftime("%d/%m/%Y")


def _componente_tempo(quantidade: int, singular: str, plural: str) -> str:
    palavra = singular if quantidade == 1 else plural
    return f"{quantidade} ({numero_extenso(quantidade)}) {palavra}"


def _frase_anos_meses_dias(anos: int, meses: int, dias: int) -> str:
    return _juntar_pt([
        _componente_tempo(anos, "ano", "anos"),
        _componente_tempo(meses, "mês", "meses"),
        _componente_tempo(dias, "dia", "dias"),
    ])


def _anos_meses_dias_comerciais(dias: int) -> tuple[int, int, int]:
    """1 ano = 365 dias e 1 mês = 30 dias, a mesma conta da averbação da ficha."""
    anos, resto = divmod(dias, 365)
    meses, dias_restantes = divmod(resto, 30)
    return anos, meses, dias_restantes


def _inteiro_nao_negativo(valor: Any) -> Optional[int]:
    if valor is None or valor == "":
        return None
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None
    if numero < 0:
        return None
    return numero


def frase_tempo_servico(
    inicio: Any,
    dias_averbacao: Any,
    *,
    professor: bool,
    referencia: Optional[date] = None,
) -> dict[str, str]:
    """
    Tempo da nomeação até a data de referência, mais a averbação.
    Sem a data de início, o tempo vem vazio e o colchete inteiro fica.
    Averbação desconhecida deixa só esse pedaço vermelho.
    """
    vazio = {"tempo": "", "complemento": "", "averbacao": "desconhecida"}
    data_inicio = _parse_data(inicio)
    hoje = referencia or date.today()
    if data_inicio is None or data_inicio > hoje:
        return vazio
    delta = relativedelta(hoje, data_inicio)
    tempo = "tempo total de " + _frase_anos_meses_dias(delta.years, delta.months, delta.days)
    dias = _inteiro_nao_negativo(dias_averbacao)
    if dias is None:
        return {"tempo": tempo, "complemento": "", "averbacao": "desconhecida"}
    if dias == 0:
        cargo = "cargo de professor" if professor else "cargo efetivo"
        return {
            "tempo": tempo,
            "complemento": (
                "integralmente prestado ao Estado de Goiás no "
                f"{cargo}, sem registro de tempo averbado"
            ),
            "averbacao": "zero",
        }
    anos, meses, resto = _anos_meses_dias_comerciais(dias)
    return {
        "tempo": tempo,
        "complemento": (
            "com registro de tempo averbado de " + _frase_anos_meses_dias(anos, meses, resto)
        ),
        "averbacao": "registrada",
    }


def frases_usufruiu_todas(
    quinquenios: Any,
    meses_usufruidos: Any,
) -> dict[str, Any]:
    """
    Frases do relato de quem já usufruiu o que implementou.
    String vazia quando o dado não fecha — o colchete fica no HTML.
    `meses_usufruidos` é o do ranking, não o saldo.
    """
    vazio: dict[str, Any] = {
        "relato": "",
        "aplicacao_usufruidos": "",
        "fechamento_usufruidos": "",
        "aplicacao_interrompidos": "",
        "conta_usufruidos": "",
        "conta_pendente": "",
        "ordinais": "",
        "meses": "",
        "periodos_interrompidos": "",
        "um_interrompido": False,
        "afastamentos": "vermelho",
        "descricao_afastamentos": "",
        "legitimidade": "vermelho",
        "reinicio": "vermelho",
        "reinicio_data": "",
        "motivo": "",
    }
    meses = ""
    if meses_usufruidos is not None and meses_usufruidos != "":
        try:
            quantidade_meses = int(meses_usufruidos)
        except (TypeError, ValueError):
            quantidade_meses = -1
        if quantidade_meses >= 0:
            meses = meses_concessao_extenso(quantidade_meses)
    vazio["meses"] = meses

    itens = _itens_usufruiu_todas(quinquenios)
    if itens is None:
        return vazio
    usufruidos = [item for item in itens if item["usufruida"]]
    interrompidos = [
        item for item in itens if item["interrompido"] and not item["usufruida"]
    ]
    pendentes = [
        item for item in itens if not item["usufruida"] and not item["interrompido"]
    ]
    modo_reinicio, data_reinicio = _reinicio_usufruiu(itens)
    return {
        "relato": _relato_usufruiu_todas(itens),
        "aplicacao_usufruidos": _juntar_pt(
            [_frase_periodo_usufruido(item) for item in usufruidos]
        ),
        "fechamento_usufruidos": _fechamento_usufruidos(len(usufruidos), meses),
        "aplicacao_interrompidos": _aplicacao_interrompidos(interrompidos),
        "conta_usufruidos": _conta_implementados_usufruidos(len(usufruidos)),
        "conta_pendente": _conta_pendente_gozo(len(pendentes)),
        "ordinais": _ordinais_quinquenios([item["ordem"] for item in usufruidos]),
        "meses": meses,
        "periodos_interrompidos": _periodos_iniciados(interrompidos),
        "um_interrompido": len(interrompidos) == 1,
        **_quadro_afastamentos(itens),
        "legitimidade": _modo_legitimidade(itens),
        "motivo": _motivo_interrupcao(itens),
        "reinicio": modo_reinicio,
        "reinicio_data": data_reinicio,
    }


def _frases_extensao_prorrogacao(
    quinquenios: Any,
    pendentes: list[dict[str, Any]],
    inicio_gozo: Any,
    meses_concessao: Any,
) -> dict[str, str]:
    try:
        meses = int(meses_concessao or 0)
    except (TypeError, ValueError):
        meses = 0
    if meses <= 0:
        return {
            "interregno_prorrogacao": "",
            "trecho_meses_prorrogacao": "",
            "trecho_lastro": "",
            "trecho_lastro_curto": "",
            "trecho_saldo_apos": "",
        }
    lastro, remanescentes = repartir_lastro_prorrogacao(pendentes, meses)
    return {
        "interregno_prorrogacao": texto_interregno_gozo(inicio_gozo, meses, quinquenios),
        "trecho_meses_prorrogacao": frase_correspondente_meses(meses),
        "trecho_lastro": frase_lastro(lastro),
        "trecho_lastro_curto": frase_lastro_curto(lastro),
        "trecho_saldo_apos": frase_saldo_apos(remanescentes),
    }
