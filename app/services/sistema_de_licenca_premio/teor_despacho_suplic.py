"""Listas HTML do teor do despacho SUPLIC, no formato Access."""

from __future__ import annotations

import html
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any, Optional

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
