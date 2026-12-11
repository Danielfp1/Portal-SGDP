"""Cálculo de quinquênios e marcação de LP usufruídas para um vínculo.

Extraído de app/scripts/licença_premio/calculo.py e marcar_lp_usurfruidos.py
sem SQL no import. Scripts de lote reutilizam as funções daqui.
"""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta
from itertools import groupby
from typing import Any, Callable, Dict, List, Optional, Set

from dateutil.relativedelta import relativedelta
from flask import session
from requests.exceptions import HTTPError

from app.config.requests import requests_session

API_TIMEOUT = 60
API_TIMEOUT_GRAVAR = 120


def _api_base() -> str:
    return (os.getenv("API_BASE_URL") or "").rstrip("/")


def _eh_sujeito_confirmacao(valor: Any) -> bool:
    if valor is True or valor == 1:
        return True
    if isinstance(valor, str):
        return valor.strip().lower() in ("true", "1")
    return False


def _ids_confirmados_set(ids: Optional[List[Any]]) -> Set[int]:
    resultado: Set[int] = set()
    if not ids:
        return resultado
    for valor in ids:
        try:
            resultado.add(int(valor))
        except (TypeError, ValueError):
            continue
    return resultado


def _id_do_item(item: Dict[str, Any]) -> Optional[int]:
    try:
        if item.get("id") is None:
            return None
        return int(item.get("id"))
    except (TypeError, ValueError):
        return None


def _averbacao_mais_antiga(averbacoes: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """A de menor data_de_inicio. Empate fica com a primeira da lista."""
    escolhida = None
    inicio_min = None
    for item in averbacoes:
        inicio = _parse_data(item.get("data_de_inicio"))
        if inicio is None:
            continue
        if inicio_min is None or inicio < inicio_min:
            inicio_min = inicio
            escolhida = item
    if escolhida is not None:
        return escolhida
    return averbacoes[0] if averbacoes else None


def selecionar_averbacoes(
    averbacoes: Optional[List[Dict[str, Any]]],
    ids: Optional[List[Any]],
) -> List[Dict[str, Any]]:
    """Escolhe as averbações do Recalcular e do PDF.

    ``ids is None`` devolve só a de menor ``data_de_inicio``.
    Lista vazia devolve nenhuma. Lista com ids devolve a interseção;
    interseção vazia volta à mais antiga.
    """
    lista = [item for item in (averbacoes or []) if isinstance(item, dict)]
    if not lista:
        return []
    if ids is None:
        mais_antiga = _averbacao_mais_antiga(lista)
        return [mais_antiga] if mais_antiga else []
    if isinstance(ids, list) and len(ids) == 0:
        return []
    escolhidos = _ids_confirmados_set(ids if isinstance(ids, list) else [])
    intersecao = [
        item for item in lista
        if _id_do_item(item) is not None and _id_do_item(item) in escolhidos
    ]
    if intersecao:
        return intersecao
    mais_antiga = _averbacao_mais_antiga(lista)
    return [mais_antiga] if mais_antiga else []


_SIGLAS_EXIGEM_CONFIRMACAO = {"DISP", "CESS", "MAND"}


def _sigla_afastamento(item: Dict[str, Any]) -> str:
    return str(item.get("tipo_afastamento") or "").strip()


def ocorrencia_entra_no_calculo(
    item: Dict[str, Any],
    ids_confirmados: Optional[Set[int]] = None,
) -> bool:
    """Quinquênios e LP usufruídas ignoram o que o analista deixou de fora.

    Item amarelo (`sujeito_confirmacao`) entra se o `id` estiver em `ids_confirmados`
    (Recalcular da ficha). DISP, CESS e MAND entram só com o id nessa lista, com flag
    0, 1 ou vazio.
    """
    ids = ids_confirmados or set()
    if _sigla_afastamento(item) in _SIGLAS_EXIGEM_CONFIRMACAO:
        item_id = _id_do_item(item)
        return item_id is not None and item_id in ids
    if _eh_sujeito_confirmacao(item.get("sujeito_confirmacao")):
        item_id = _id_do_item(item)
        return item_id is not None and item_id in ids
    return True


def filtrar_ocorrencias_do_calculo(
    lista: List[Dict[str, Any]],
    ids_confirmados: Optional[Set[int]] = None,
) -> List[Dict[str, Any]]:
    ids = ids_confirmados if isinstance(ids_confirmados, set) else _ids_confirmados_set(ids_confirmados)
    return [item for item in lista if ocorrencia_entra_no_calculo(item, ids)]


# Zero: um dia já interrompe, e esses dias não empurram o fim.
_LIMITES_LICENCA = {
    "LIP": 0,
    "LAC": 0,
    "LMB": 60,
    "LMA": 90,
    "DISP": 0,
    "CESS": 0,
    "MAND": 0,
}


def status_interrompido(status) -> bool:
    """True só para o texto INTERROMPIDO, sem espaços nas pontas."""
    if not isinstance(status, str):
        return False
    return status.strip() == "INTERROMPIDO"


def interrompido_conta(inicio, fim) -> bool:
    """Interrompido conta quando o fim alcança o quinquênio fechado ou passa dele."""
    inicio_data = _parse_data(inicio)
    fim_data = _parse_data(fim)
    if inicio_data is None or fim_data is None:
        return False
    fim_fechado = inicio_data + relativedelta(years=5) - relativedelta(days=1)
    return fim_data >= fim_fechado


def data_aposentadoria_informada(
    data_retroativa: Optional[date],
    data_publicacao: Optional[date],
) -> Optional[date]:
    """Retroativa quando existe. Sem ela, a data de publicação."""
    if data_retroativa is not None:
        return data_retroativa
    return data_publicacao


def data_corte_quinquenio(
    data_marco: date,
    data_retroativa: Optional[date],
    data_publicacao: Optional[date],
) -> Optional[date]:
    """
    Data de aposentadoria que fecha o quinquênio.

    Entra no dia do marco ou antes. Retroativa posterior ao marco
    não cede o lugar à publicação.
    """
    candidata = data_aposentadoria_informada(data_retroativa, data_publicacao)
    if candidata is None or candidata > data_marco:
        return None
    return candidata


def limite_contagem_quinquenio(
    data_marco: date,
    data_fim_vinculo: Optional[date],
    data_corte_aposentadoria: Optional[date] = None,
) -> date:
    """
    Limite exclusivo passado a listar_quinquenios.

    Sem exclusão nem aposentadoria no marco, o limite continua o marco.
    Exclusão ou aposentadoria no dia do marco ou antes: esse dia entra,
    e o limite é o dia seguinte. As duas presentes: vale a que fecha primeiro.
    """
    limites: List[date] = []
    if data_fim_vinculo is not None and data_fim_vinculo <= data_marco:
        limites.append(data_fim_vinculo + timedelta(days=1))
    if data_corte_aposentadoria is not None and data_corte_aposentadoria <= data_marco:
        limites.append(data_corte_aposentadoria + timedelta(days=1))
    if not limites:
        return data_marco
    return min(limites)


def fim_inclusivo_tempo_servico(
    data_fim_vinculo: Optional[date],
    data_retroativa: Optional[date],
    data_publicacao: Optional[date],
    hoje: Optional[date] = None,
) -> Optional[date]:
    """
    Último dia que entra no tempo de serviço.

    None pede a contagem até ontem. Aposentadoria de hoje ou futura não alonga
    e, se for a retroativa, não volta para a publicação.
    """
    referencia = hoje or date.today()
    ontem = referencia - timedelta(days=1)
    candidata = data_aposentadoria_informada(data_retroativa, data_publicacao)
    if candidata is not None and candidata > ontem:
        if data_fim_vinculo is not None and data_fim_vinculo <= ontem:
            return data_fim_vinculo
        return None
    if candidata is None:
        return data_fim_vinculo
    if data_fim_vinculo is None:
        return candidata
    return min(data_fim_vinculo, candidata)


def tempo_de_servico_ate(
    inicio: date,
    data_fim_vinculo: Optional[date],
    data_retroativa: Optional[date] = None,
    data_publicacao: Optional[date] = None,
    hoje: Optional[date] = None,
) -> int:
    """
    Dias de serviço do início até o fim, os dois dias incluídos.

    Sem fim, conta até ontem: (hoje − início), sem somar o dia de hoje.
    A aposentadoria (retroativa, ou publicação) encerra quando é ontem ou antes.
    """
    fim = fim_inclusivo_tempo_servico(
        data_fim_vinculo,
        data_retroativa,
        data_publicacao,
        hoje,
    )
    if fim is None:
        referencia = hoje or date.today()
        return (referencia - inicio).days
    return max(0, (fim - inicio).days + 1)


def periodo_cabe_antes_do_marco(fim: date, data_marco: date) -> bool:
    """
    O marco é o limite da contagem. Suspensão empurra o fim; se esse fim
    cai no marco ou depois, o quinquênio não fechou e fica de fora.
    """
    return fim < data_marco


def proxima_ordem_quinquenio(ordem: int, status, inicio, fim):
    """
    Devolve a ordem acumulada e a ordem gravada na linha.

    Interrompido que acaba antes do quinquênio fechado grava 0 e não consome
    número. Interrompido de 5 anos ou mais, e qualquer outro status, entram
    na sequência.
    """
    if status_interrompido(status) and not interrompido_conta(inicio, fim):
        return ordem, 0
    ordem += 1
    return ordem, ordem


def _fim_nominal_quinquenio(inicio: date) -> date:
    return inicio + relativedelta(years=5) - relativedelta(days=1)


def _dias_da_licenca_no_periodo(inicio_licenca: date, fim_licenca: date, inicio_periodo: date) -> int:
    """Dias do maior entre o início da licença e o do período até o término, inclusive."""
    inicio_contagem = max(inicio_licenca, inicio_periodo)
    if fim_licenca < inicio_contagem:
        return 0
    return (fim_licenca - inicio_contagem).days + 1


def _licencas_contaveis(
    afastamentos: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Licenças com sigla de limite e intervalo válido, na ordem da lista."""
    licencas = []
    for indice, item in enumerate(afastamentos or []):
        sigla = item.get("tipo_afastamento")
        if sigla not in _LIMITES_LICENCA:
            continue
        inicio_licenca = _parse_data(item.get("data_de_inicio"))
        fim_licenca = _parse_data(item.get("data_de_termino"))
        if inicio_licenca is None or fim_licenca is None or fim_licenca < inicio_licenca:
            continue
        licencas.append({
            "indice": indice,
            "sigla": sigla,
            "inicio": inicio_licenca,
            "fim": fim_licenca,
        })
    return licencas


def _blocos_na_janela(
    licencas: List[Dict[str, Any]],
    inicio_periodo: date,
    fim_limite: date,
) -> List[Dict[str, Any]]:
    """Blocos contínuos da mesma sigla que tocam a janela.

    O registro entra no bloco aberto quando o início é no máximo o dia
    seguinte ao término. Sobreposição entra no mesmo bloco. Quem começa
    depois da janela entra só se continua um bloco já aberto.
    """
    por_sigla: Dict[str, List[Dict[str, Any]]] = {}
    for item in licencas:
        if item["fim"] < inicio_periodo:
            continue
        por_sigla.setdefault(item["sigla"], []).append(item)

    blocos = []
    for sigla, grupo in por_sigla.items():
        grupo.sort(key=lambda item: (item["inicio"], item["fim"], item["indice"]))
        atual = None
        for item in grupo:
            if atual is not None and item["inicio"] <= atual["fim"] + relativedelta(days=1):
                if item["fim"] > atual["fim"]:
                    atual["fim"] = item["fim"]
                if item["indice"] < atual["ordem"]:
                    atual["ordem"] = item["indice"]
                continue
            if atual is not None:
                blocos.append(atual)
                atual = None
            if item["inicio"] > fim_limite:
                continue
            atual = {
                "sigla": sigla,
                "inicio": item["inicio"],
                "fim": item["fim"],
                "ordem": item["indice"],
            }
        if atual is not None:
            blocos.append(atual)
    return blocos


def _bloco_que_estoura(
    blocos: List[Dict[str, Any]],
    inicio_periodo: date,
) -> Optional[Dict[str, Any]]:
    """O estouro de início mais cedo.

    No mesmo início, fica o término mais cedo. No mesmo término, a ordem na lista.
    """
    escolhido = None
    chave_escolhida = None
    for bloco in blocos:
        dias = _dias_da_licenca_no_periodo(bloco["inicio"], bloco["fim"], inicio_periodo)
        if dias <= _LIMITES_LICENCA[bloco["sigla"]]:
            continue
        inicio_bloco = max(bloco["inicio"], inicio_periodo)
        chave = (inicio_bloco, bloco["fim"], bloco["ordem"])
        if chave_escolhida is None or chave < chave_escolhida:
            chave_escolhida = chave
            escolhido = bloco
    return escolhido


def fechar_periodo_quinquenio(
    inicio: date,
    afastamentos: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Fecha um quinquênio com a lista de afastamentos já em memória.

    DISP, CESS, MAND, LIP e LAC interrompem com um dia ou mais: o fim é o último
    dia do bloco e esses dias não empurram o fim. LMB estoura acima de 60
    e LMA acima de 90. Sem estouro, a soma dos blocos empurra o fim nominal
    e a janela é relida. VERIFICAR não entra. Prorrogação segue a sigla já
    gravada no item.
    """
    inicio_periodo = _parse_data(inicio)
    if inicio_periodo is None:
        raise ValueError("Início do quinquênio sem data.")

    fim_nominal = _fim_nominal_quinquenio(inicio_periodo)
    fim_limite = fim_nominal
    licencas = _licencas_contaveis(afastamentos)

    while True:
        blocos = _blocos_na_janela(licencas, inicio_periodo, fim_limite)
        estouro = _bloco_que_estoura(blocos, inicio_periodo)
        if estouro is not None:
            return {
                "status": "INTERROMPIDO",
                "fim": estouro["fim"],
                "justificativa": estouro["sigla"],
            }

        total = sum(
            _dias_da_licenca_no_periodo(bloco["inicio"], bloco["fim"], inicio_periodo)
            for bloco in blocos
        )
        if total == 0:
            return {"status": "ADQUIRIDO", "fim": fim_nominal, "justificativa": ""}

        fim_novo = fim_nominal + relativedelta(days=total)
        if fim_novo == fim_limite:
            return {
                "status": "SUSPENSO - ADQUIRIDO",
                "fim": fim_novo,
                "justificativa": "",
            }
        fim_limite = fim_novo


def _inicio_disp_cess_sem_termino(afastamentos: List[Dict[str, Any]]) -> Optional[date]:
    """Menor início de DISP, CESS ou MAND sem término já presente na lista.

    A confirmação acontece antes, na montagem. LIP e LAC sem término não param.
    """
    marco = None
    for item in afastamentos or []:
        if _sigla_afastamento(item) not in _SIGLAS_EXIGEM_CONFIRMACAO:
            continue
        if _parse_data(item.get("data_de_termino")) is not None:
            continue
        inicio_aberto = _parse_data(item.get("data_de_inicio"))
        if inicio_aberto is None:
            continue
        if marco is None or inicio_aberto < marco:
            marco = inicio_aberto
    return marco


def listar_quinquenios(
    inicio: date,
    data_marco: date,
    afastamentos: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Lista os quinquênios que fecham antes do marco.

    O fim definitivo, já com a soma dos blocos ou o último dia do bloco
    que estourou, no marco ou depois deixa o período de fora. DISP, CESS ou MAND
    sem término: o período que chega nesse início não entra e a lista para,
    sem gravar INTERROMPIDO. Quem fecha inteiro antes permanece.
    """
    inicio_periodo = _parse_data(inicio)
    marco = _parse_data(data_marco)
    if inicio_periodo is None or marco is None:
        raise ValueError("Início ou marco do quinquênio sem data.")

    marco_aberto = _inicio_disp_cess_sem_termino(afastamentos)
    lista: List[Dict[str, Any]] = []
    ordem = 0
    fim_nominal = _fim_nominal_quinquenio(inicio_periodo)
    while fim_nominal < marco:
        avaliacao = fechar_periodo_quinquenio(inicio_periodo, afastamentos)
        fim = avaliacao["fim"]
        if marco_aberto is not None and fim >= marco_aberto:
            break
        if not periodo_cabe_antes_do_marco(fim, marco):
            break
        status = avaliacao["status"]
        ordem, ordem_gravada = proxima_ordem_quinquenio(ordem, status, inicio_periodo, fim)
        lista.append({
            "ordem_quinquenio": ordem_gravada,
            "inicio": inicio_periodo.strftime("%Y-%m-%d"),
            "fim": fim.strftime("%Y-%m-%d"),
            "status_q": status,
            "justificativa": avaliacao["justificativa"],
        })
        inicio_periodo = fim + relativedelta(days=1)
        fim_nominal = _fim_nominal_quinquenio(inicio_periodo)
    return lista


def normalizar_intervalos(
    lista: List[Dict[str, Any]],
    ids_confirmados: Optional[Set[int]] = None,
) -> List[Dict[str, Any]]:
    def parse(a):
        a = dict(a)
        inicio_item = _parse_data(a.get("data_de_inicio"))
        fim_item = _parse_data(a.get("data_de_termino"))
        if inicio_item is None or fim_item is None or fim_item < inicio_item:
            return None
        a["_inicio"] = inicio_item
        a["_fim"] = fim_item
        return a

    itens = [
        item
        for item in (
            parse(a) for a in filtrar_ocorrencias_do_calculo(lista, ids_confirmados)
        )
        if item is not None
    ]
    itens.sort(key=lambda x: (x.get("tipo_afastamento") or "", x["_inicio"], x["_fim"]))
    resultado_final = []

    for _tipo, grupo in groupby(itens, key=lambda x: x.get("tipo_afastamento")):
        grupo_filtrado = list(grupo)
        grupo_filtrado.sort(key=lambda x: x["_inicio"])
        merged = []
        for item in grupo_filtrado:
            if not merged:
                merged.append(item)
                continue
            last = merged[-1]
            if item["_inicio"] <= last["_fim"]:
                if item["_fim"] > last["_fim"]:
                    last["_fim"] = item["_fim"]
                    last["data_de_termino"] = last["_fim"].strftime("%Y-%m-%d")
            else:
                merged.append(item)
        resultado_final.extend(merged)

    resultado_final.sort(key=lambda x: x["_inicio"])
    for r in resultado_final:
        r.pop("_inicio", None)
        r.pop("_fim", None)
    return resultado_final


def _post_json(path: str, payload: Dict[str, Any], timeout: int = API_TIMEOUT) -> Any:
    response = requests_session.post(
        f"{_api_base()}{path}",
        json=payload,
        timeout=timeout,
    )
    dados = response.json() if response.content else {}
    if response.status_code >= 400:
        if isinstance(dados, dict):
            dados.setdefault("status", "error")
            dados.setdefault("message", f"Falha HTTP {response.status_code} em {path}.")
            dados["http_status"] = response.status_code
            return dados
        return {
            "status": "error",
            "message": f"Falha HTTP {response.status_code} em {path}.",
            "http_status": response.status_code,
        }
    return dados


def _parse_data(valor: Any) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        return datetime.strptime(valor[:10], "%Y-%m-%d").date()
    return None


def juntar_afastamentos_do_calculo(
    lista: List[Dict[str, Any]],
    ids_confirmados: Optional[Set[int]] = None,
) -> List[Dict[str, Any]]:
    """Intervalos do fechamento mais DISP, CESS ou MAND confirmada sem término.

    Sem término, LIP e LAC saem. DISP, CESS e MAND confirmadas permanecem para
    a lista parar no período que cruza o início.
    """
    ids = ids_confirmados if isinstance(ids_confirmados, set) else _ids_confirmados_set(ids_confirmados)
    abertos: List[Dict[str, Any]] = []
    demais: List[Dict[str, Any]] = []
    for item in lista or []:
        if not isinstance(item, dict):
            continue
        sem_termino = _parse_data(item.get("data_de_termino")) is None
        if _sigla_afastamento(item) in _SIGLAS_EXIGEM_CONFIRMACAO and sem_termino:
            if ocorrencia_entra_no_calculo(item, ids):
                abertos.append(item)
            continue
        demais.append(item)
    fechados = normalizar_intervalos(demais, ids) if demais else []
    return fechados + abertos


def checar_lp_meses(
    lista_vinculos_id: List[int],
    on_erro: Optional[Callable[..., None]] = None,
    lp_confirmadas: Optional[List[Any]] = None,
) -> int:
    """Total de meses de LP (30 dias = 1 mês), incluindo o dia inicial."""
    ids_lp = _ids_confirmados_set(lp_confirmadas)
    try:
        data = _post_json(
            "/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
            {"vinculos_id": lista_vinculos_id},
        )
        if isinstance(data, dict) and data.get("status") == "error":
            if on_erro:
                on_erro(
                    "buscar_lp_usufruidas",
                    data.get("message") or "",
                    vinculo_id=lista_vinculos_id[0] if lista_vinculos_id else None,
                    traceback=data.get("traceback"),
                )
            return 0
        itens = data if isinstance(data, list) else (data.get("data") if isinstance(data, dict) else [])
        if not isinstance(itens, list):
            itens = []
        itens = filtrar_ocorrencias_do_calculo(itens, ids_lp)
    except Exception as exc:
        if on_erro:
            on_erro(
                "buscar_lp_usufruidas",
                str(exc),
                vinculo_id=lista_vinculos_id[0] if lista_vinculos_id else None,
            )
        return 0

    itens = sorted(itens, key=lambda x: x.get("data_de_inicio") or "")
    total_dias = 0
    for item in itens:
        inicio = _parse_data(item.get("data_de_inicio"))
        fim = _parse_data(item.get("data_de_termino"))
        if not inicio or not fim:
            continue
        total_dias += (fim - inicio).days + 1
    return round(total_dias / 30)


def contar_lp_usufruidas_90_dias(
    itens: List[Dict[str, Any]],
    ids_confirmados: Optional[Set[int]] = None,
) -> Dict[str, int]:
    """Blocos de 90 dias e os meses que sobram (0, 1 ou 2).

    Cada bloco completo é uma LP usufruída. O resto dos dias vira meses
    pela divisão inteira por 30. Abaixo de 30 dias o mês não fecha.
    """
    registros = sorted(
        filtrar_ocorrencias_do_calculo(itens, ids_confirmados),
        key=lambda x: x.get("data_de_inicio") or "",
    )
    lp_usufruidos = 0
    acumulado_dias = 0
    for item in registros:
        inicio = _parse_data(item.get("data_de_inicio"))
        fim = _parse_data(item.get("data_de_termino"))
        if not inicio or not fim:
            continue
        acumulado_dias += (fim - inicio).days + 1
        while acumulado_dias >= 90:
            lp_usufruidos += 1
            acumulado_dias -= 90
    return {
        "quantidade": lp_usufruidos,
        "meses_parciais": acumulado_dias // 30,
    }


def montar_payload_calculo_vinculo(
    vinculo_id: int,
    cpf: str,
    cargo: str,
    data_inicio: date,
    data_nascimento: Optional[date],
    usuario_id: int,
    on_erro: Optional[Callable[..., None]] = None,
    afastamentos_confirmados: Optional[List[Any]] = None,
    lp_confirmadas: Optional[List[Any]] = None,
    averbacoes_ids: Optional[List[Any]] = None,
    data_fim_vinculo: Optional[date] = None,
    data_publicacao_aposentadoria: Optional[date] = None,
    data_retroativa_aposentadoria: Optional[date] = None,
) -> Optional[Dict[str, Any]]:
    """Monta o payload de incluir_quinquenios para um vínculo (lógica de calculo.py).

    Com averbações escolhidas, o 1º quinquênio começa no menor data_de_inicio
    delas e o marco 2020 não soma dias. Sem nenhuma escolhida, o início é a
    nomeação. ``averbacoes_ids is None`` fica só com a mais antiga.

    Os afastamentos são buscados uma vez, sem recortar o período. O fim
    definitivo, depois de repetir a soma ou alongar a mesma sigla, precisa
    cair antes do limite. O limite é o marco, salvo quando a exclusão ou a
    aposentadoria (retroativa, ou publicação) cai nesse dia ou antes: aí
    esse dia entra. Retroativa posterior ao marco não usa a publicação.
    Se esse fim chega ao limite ou passa dele, o período não entra.
    """
    ids_afastamentos = _ids_confirmados_set(afastamentos_confirmados)
    cargo = _cargo_para_marco(cargo)
    if "Professor" in cargo:
        data_marco = date(2020, 4, 28)
        tipo_cargo = "Prof"
    else:
        data_marco = date(2020, 7, 30)
        tipo_cargo = "Admin"

    inicio = data_inicio
    resposta_averb = _post_json(
        "/api/sistema_de_licenca_premio/buscar_lp_averbacoes",
        {"vinculo_id": vinculo_id},
    )
    if isinstance(resposta_averb, dict) and resposta_averb.get("status") == "error":
        if on_erro:
            on_erro(
                "averbacao",
                resposta_averb.get("message") or "",
                vinculo_id=vinculo_id,
                traceback=resposta_averb.get("traceback"),
            )
        return None
    averbacoes_data = []
    if isinstance(resposta_averb, dict):
        averbacoes_data = resposta_averb.get("data") or []
    averbacoes_data = selecionar_averbacoes(averbacoes_data, averbacoes_ids)

    inicio_averbacao_min = None
    fim_averbacao_max = None
    for averbacao in averbacoes_data:
        inicio_averb = _parse_data(averbacao.get("data_de_inicio"))
        fim_averb = _parse_data(averbacao.get("data_de_termino"))
        if inicio_averb and (inicio_averbacao_min is None or inicio_averb < inicio_averbacao_min):
            inicio_averbacao_min = inicio_averb
        if fim_averb and (fim_averbacao_max is None or fim_averb > fim_averbacao_max):
            fim_averbacao_max = fim_averb

    if inicio_averbacao_min is not None:
        inicio = inicio_averbacao_min

    inicio_de_cargo = inicio
    resposta = _post_json(
        "/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo",
        {"vinculo_id": vinculo_id},
    )
    if isinstance(resposta, dict) and resposta.get("status") == "error":
        if on_erro:
            on_erro(
                "afastamentos",
                resposta.get("message") or "",
                vinculo_id=vinculo_id,
                traceback=resposta.get("traceback"),
            )
        return None
    afastamentos_data = []
    if isinstance(resposta, dict):
        afastamentos_data = resposta.get("data") or []
    afastamentos = []
    if afastamentos_data:
        afastamentos = juntar_afastamentos_do_calculo(afastamentos_data, ids_afastamentos)

    lista_quinquenios: List[Dict[str, Any]] = []
    corte_aposentadoria = data_corte_quinquenio(
        data_marco,
        data_retroativa_aposentadoria,
        data_publicacao_aposentadoria,
    )
    limite = limite_contagem_quinquenio(data_marco, data_fim_vinculo, corte_aposentadoria)
    for linha in listar_quinquenios(inicio, limite, afastamentos):
        linha["usufruida"] = False
        linha["tipo_cargo"] = tipo_cargo
        lista_quinquenios.append(linha)

    if inicio_averbacao_min and lista_quinquenios:
        dias_intervalo = 0
        if fim_averbacao_max:
            dias_intervalo = max(0, (data_inicio - fim_averbacao_max).days - 1)
        texto_inicio = (
            f"INÍCIO: averbação {inicio_averbacao_min.strftime('%d/%m/%Y')} "
            f"| intervalo à nomeação: {dias_intervalo} dias"
        )
        primeiro = lista_quinquenios[0]
        if primeiro.get("justificativa"):
            primeiro["justificativa"] += " | " + texto_inicio
        else:
            primeiro["justificativa"] = texto_inicio

    partes_descricao = [
        f"{q['ordem_quinquenio']}º | {(q.get('status_q') or '').strip()} | {(q.get('justificativa') or '').strip()}"
        for q in lista_quinquenios
    ]
    descricao = "\n".join(p for p in partes_descricao if p)
    meses_lp_usufruidos = checar_lp_meses(
        [vinculo_id],
        on_erro=on_erro,
        lp_confirmadas=lp_confirmadas,
    )
    meses_adquiridos = len(
        [q for q in lista_quinquenios if "ADQUIRIDO" in (q.get("status_q") or "")]
    ) * 3
    tempo_de_servico = tempo_de_servico_ate(
        inicio_de_cargo,
        data_fim_vinculo,
        data_retroativa_aposentadoria,
        data_publicacao_aposentadoria,
    )
    idade_dias = None
    if data_nascimento:
        idade_dias = (date.today() - data_nascimento).days

    return {
        "usuario_id": usuario_id,
        "vinculo_id_calculado": vinculo_id,
        "descricao": descricao,
        "meses_adquiridos": meses_adquiridos,
        "meses_usufruidos": meses_lp_usufruidos,
        "tempo_de_servico": tempo_de_servico,
        "idade_dias": idade_dias,
        "tipo_cargo": tipo_cargo,
        "quinquenios": lista_quinquenios,
    }


def _cargo_para_marco(cargo: Any) -> str:
    """O traço da API não é cargo. Texto com Professor usa o marco de abril."""
    if not isinstance(cargo, str):
        return ""
    texto = cargo.strip()
    if texto == "-":
        return ""
    return texto


def _dados_do_servidor(vinculo_id: int) -> Dict[str, Any]:
    """CPF, cargo e datas do vínculo. Sem cadastro, o mesmo erro do cálculo."""
    from app.services.sistema_de_licenca_premio.sistema_de_licenca_premio import (
        buscar_dados_do_servidor_service,
    )

    try:
        resposta = buscar_dados_do_servidor_service(vinculo_id)
    except HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        if status_code == 404:
            return {"status": "error", "message": "Vínculo não encontrado."}
        raise
    except RuntimeError as exc:
        if "não encontrado" in str(exc).lower():
            return {"status": "error", "message": "Vínculo não encontrado."}
        raise

    dados = resposta.get("data") if isinstance(resposta, dict) else None
    if not isinstance(dados, dict):
        return {"status": "error", "message": "Vínculo não encontrado."}
    return dados


def calcular_vinculo_lp_service(
    vinculo_id: Any,
    usuario_id: Any,
    afastamentos_confirmados: Optional[List[Any]] = None,
    lp_confirmadas: Optional[List[Any]] = None,
    averbacoes_ids: Optional[List[Any]] = None,
    processo: Optional[str] = None,
    processo_lp_id: Any = None,
) -> Dict[str, Any]:
    """Calcula quinquênios de um vínculo, grava e marca LPs usufruídas."""
    try:
        vinculo_id_int = int(vinculo_id)
    except (TypeError, ValueError):
        return {"status": "error", "message": "vinculo_id inválido."}
    try:
        usuario_id_int = int(usuario_id)
    except (TypeError, ValueError):
        return {"status": "error", "message": "Usuário não identificado."}

    dados_servidor = _dados_do_servidor(vinculo_id_int)
    if dados_servidor.get("status") == "error":
        return dados_servidor
    data_inicio = _parse_data(dados_servidor.get("data_inicio_vinculo"))
    if not data_inicio:
        return {"status": "error", "message": "Vínculo sem data de início."}

    payload = montar_payload_calculo_vinculo(
        vinculo_id=vinculo_id_int,
        cpf=dados_servidor.get("cpf") or "",
        cargo=dados_servidor.get("cargo_atual"),
        data_inicio=data_inicio,
        data_nascimento=_parse_data(dados_servidor.get("data_nascimento")),
        data_fim_vinculo=_parse_data(dados_servidor.get("data_fim_vinculo") or None),
        data_publicacao_aposentadoria=_parse_data(
            dados_servidor.get("data_publicacao_aposentadoria") or None
        ),
        data_retroativa_aposentadoria=_parse_data(
            dados_servidor.get("data_retroativa_aposentadoria") or None
        ),
        usuario_id=usuario_id_int,
        afastamentos_confirmados=afastamentos_confirmados,
        lp_confirmadas=lp_confirmadas,
        averbacoes_ids=averbacoes_ids,
    )
    if not payload:
        return {
            "status": "error",
            "message": "Não foi possível calcular os quinquênios deste vínculo.",
        }

    gravacao = _post_json(
        "/api/sistema_de_licenca_premio/incluir_quinquenios",
        {"usuario_id": usuario_id_int, "data": [payload]},
        timeout=API_TIMEOUT_GRAVAR,
    )
    if isinstance(gravacao, dict) and gravacao.get("status") == "error":
        return {
            "status": "error",
            "message": gravacao.get("message") or "Erro ao gravar quinquênios.",
            "http_status": gravacao.get("http_status") or 400,
        }

    lp_resp = _post_json(
        "/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
        {"vinculos_id": [vinculo_id_int]},
    )
    itens = []
    if isinstance(lp_resp, list):
        itens = lp_resp
    elif isinstance(lp_resp, dict):
        if lp_resp.get("status") == "error":
            return {
                "status": "error",
                "message": lp_resp.get("message") or "Erro ao buscar LP usufruídas.",
                "http_status": lp_resp.get("http_status") or 400,
            }
        itens = lp_resp.get("data") or []

    contagem = contar_lp_usufruidas_90_dias(
        itens if isinstance(itens, list) else [],
        _ids_confirmados_set(lp_confirmadas),
    )
    quantidade = contagem["quantidade"]
    meses_parciais = contagem["meses_parciais"]
    marcacao = _post_json(
        "/api/sistema_de_licenca_premio/marcar_lp_usufruidas",
        {
            "data": [{
                "vinculo_id": vinculo_id_int,
                "quantidade_lp_usufruidas": quantidade,
                "meses_parciais": meses_parciais,
            }],
        },
        timeout=API_TIMEOUT_GRAVAR,
    )
    if isinstance(marcacao, dict) and marcacao.get("status") == "error":
        return {
            "status": "error",
            "message": marcacao.get("message") or "Erro ao marcar LP usufruídas.",
            "http_status": marcacao.get("http_status") or 400,
        }

    numero_processo = str(processo or "").strip()
    if numero_processo:
        corpo_confirmacao = {
            "processo": numero_processo,
            "vinculo_id": vinculo_id_int,
            "afastamentos": list(afastamentos_confirmados or []),
            "lp": list(lp_confirmadas or []),
        }
        if processo_lp_id not in (None, ""):
            corpo_confirmacao["processo_lp_id"] = processo_lp_id
        if averbacoes_ids is not None:
            corpo_confirmacao["averbacoes"] = list(averbacoes_ids)
        confirmacao = _post_json(
            "/api/sistema_de_licenca_premio/salvar_ocorrencias_confirmadas",
            corpo_confirmacao,
            timeout=API_TIMEOUT_GRAVAR,
        )
        if isinstance(confirmacao, dict) and confirmacao.get("status") == "error":
            return {
                "status": "error",
                "message": confirmacao.get("message") or "Erro ao salvar as ocorrências confirmadas.",
                "http_status": confirmacao.get("http_status") or 400,
            }

    return {
        "status": "success",
        "message": "Cálculo atualizado para este servidor.",
        "vinculo_id": vinculo_id_int,
        "quinquenios": len(payload.get("quinquenios") or []),
        "lp_usufruidas": quantidade,
        "meses_parciais": meses_parciais,
    }


def usuario_id_da_sessao() -> Optional[int]:
    usuario = session.get("usuario") or {}
    try:
        return int(usuario.get("id"))
    except (TypeError, ValueError):
        return None
