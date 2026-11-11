"""
Preenche evento_ficha_analise e sincroniza meses e quinquênios do Access.

Fila: ProcessoLP vigente, status 8.
Ficha: só chave vazia (ausente, null, branco ou JSON nulo). A escolha do
anexo é a de importar_requisicoes_access_processos_ranking.py.

Meses: qtd_meses_concedido = qtd_licencas * 3 da única REQUISICOES daquele
número. Sem linha, mais de uma ou qtd_licencas inválida: o SQL não muda.
Se o valor muda, meses_usufruidos soma a diferença e o histórico
sincronizar_access_status_8 guarda só o anterior e o novo.

Quinquênios: o registro de cálculo de maior id daquele vínculo é trocado
pelo conjunto válido de QUINQUENIOS_GERAL, uma vez por vínculo na execução.

Access é somente leitura. A leitura SQL fecha antes do Access e do SEI.
Cada linha conclui sozinha (commit, ou flush + rollback se SIMULACAO).

SIMULACAO = True por padrão. O SEI é chamado; o SQL não fica gravado.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import sys
from dataclasses import dataclass
from datetime import date
from typing import Any, Optional

import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from dotenv import load_dotenv

from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
from app.models.sistema_de_licenca_premio.Quinquenios import Quinquenios
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp

STATUS_CONCESSAO = 8
ACAO_HISTORICO = "preencher_ficha_sei"
ACAO_SYNC_ACCESS = "sincronizar_access_status_8"
SIMULACAO = False
LIMITE_STATUS_Q = 20
LIMITE_JUSTIFICATIVA = 255
# A coluna no modelo está anotada como TINYINT (0 a 255).
LIMITE_ORDEM_QUINQUENIO = 255

ALIASES_REQUISICOES = {
    "processo": ("processo",),
    "qtd_licencas": ("qtd_licencas", "qtdlicencas", "qtd_licenca"),
}
ALIASES_QUINQUENIOS = {
    "vinculo": ("vinculo",),
    "linha": ("linha",),
    "inicio": ("data_inicio_quinquenio",),
    "fim": ("data_fim_quinquenio",),
    "status": ("status",),
    "obs": ("obs",),
    "gozado": ("gozado",),
}


@dataclass(frozen=True)
class LinhaFila:
    processo_id: int
    numero: str
    vinculo_id: Optional[int]
    numero_vinculo: Optional[int]


@dataclass(frozen=True)
class LinhaQuinquenio:
    ordem: Optional[int]
    inicio: Optional[date]
    fim: Optional[date]
    status_q: Optional[str]
    justificativa: Optional[str]
    usufruida: bool
    motivo: Optional[str]


def _modulo_import_access():
    """Carrega a regra de ficha do import do Access sem executar o lote."""
    caminho = os.path.join(
        os.path.dirname(__file__),
        "importar_requisicoes_access_processos_ranking.py",
    )
    spec = importlib.util.spec_from_file_location(
        "importar_requisicoes_access_processos_ranking",
        caminho,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Não foi possível carregar {caminho}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


IMPORT_ACCESS = _modulo_import_access()


def json_com_ficha(eventos_atuais: Any, numero_ficha: str) -> dict:
    """
    Copia o JSON e grava só a ficha.
    JSON nulo vira o padrão da LP, com as outras chaves nulas.
    """
    if isinstance(eventos_atuais, dict):
        base = copy.deepcopy(eventos_atuais)
    else:
        base = copy.deepcopy(IMPORT_ACCESS.EVENTOS_JSON_LP_DEFAULT)
    base["evento_ficha_analise"] = numero_ficha
    return base


def soltar_leitura() -> None:
    """Fecha a transação do SELECT. Access e SEI não seguram lock."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha. SIMULACAO envia o SQL e desfaz em seguida."""
    if SIMULACAO:
        db.session.flush()
        db.session.rollback()
        return
    db.session.commit()


def ler_fila() -> tuple[dict[str, list[int]], list[LinhaFila], dict]:
    """
    Lê vigentes status 8 e fecha a leitura.
    Devolve a fila da ficha (número → ids com chave vazia), cada linha e as contagens.
    """
    linhas = (
        db.session.query(
            ProcessoLP.id,
            ProcessoLP.processo,
            ProcessoLP.vinculo_id,
            ProcessoLP.eventos_json,
            Vinculo.vinculo,
        )
        .outerjoin(Vinculo, ProcessoLP.vinculo_id == Vinculo.id)
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            ProcessoLP.status_id == STATUS_CONCESSAO,
        )
        .all()
    )
    grupos: dict[str, list[int]] = {}
    fila: list[LinhaFila] = []
    contagens = {
        "lidas": len(linhas),
        "ja_preenchida_leitura": 0,
        "sem_numero": 0,
    }
    for processo_id, numero, vinculo_id, eventos, numero_vinculo in linhas:
        texto = (numero or "").strip()
        fila.append(
            LinhaFila(
                processo_id=int(processo_id),
                numero=texto,
                vinculo_id=int(vinculo_id) if vinculo_id is not None else None,
                numero_vinculo=IMPORT_ACCESS.normalizar_numero_vinculo(numero_vinculo),
            )
        )
        if not texto:
            contagens["sem_numero"] += 1
            continue
        if IMPORT_ACCESS.ficha_esta_preenchida(eventos):
            contagens["ja_preenchida_leitura"] += 1
            continue
        grupos.setdefault(texto, []).append(int(processo_id))
    soltar_leitura()
    return grupos, fila, contagens


def linha_ainda_vale(processo: Optional[ProcessoLP]) -> bool:
    if processo is None or processo.invalidado:
        return False
    return processo.status_id == STATUS_CONCESSAO


def gravar_uma_linha(processo_id: int, numero_ficha: str, contadores: dict) -> None:
    """Uma linha: relê, grava a ficha se ainda estiver vazia, conclui a transação."""
    processo = (
        db.session.query(ProcessoLP)
        .filter(ProcessoLP.id == processo_id)
        .first()
    )
    if processo is None or not linha_ainda_vale(processo):
        soltar_leitura()
        contadores["puladas"] += 1
        print(f"  [pulada] id={processo_id}: não está mais vigente no status 8", flush=True)
        return

    if IMPORT_ACCESS.ficha_esta_preenchida(processo.eventos_json):
        soltar_leitura()
        contadores["ficha_ja_preenchida"] += 1
        return

    anterior = None
    if isinstance(processo.eventos_json, dict):
        anterior = processo.eventos_json.get("evento_ficha_analise")
    numero = processo.processo
    processo.eventos_json = json_com_ficha(processo.eventos_json, numero_ficha)
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=None,
            status_id_novo=None,
            dado_anterior={"eventos_json": {"evento_ficha_analise": anterior}},
            dado_novo={"eventos_json": {"evento_ficha_analise": numero_ficha}},
            processo_lp=processo,
        )
    )
    try:
        concluir_linha()
    except Exception:
        db.session.rollback()
        raise

    contadores["ficha_gravada"] += 1
    print(
        f"  [ficha] processo={numero} id={processo_id} "
        f"evento_ficha_analise={numero_ficha}",
        flush=True,
    )


def processar_numero(numero: str, ids: list[int], contadores: dict) -> None:
    """Consulta o SEI sem transação aberta e grava cada linha em seguida."""
    numero_ficha, situacao = IMPORT_ACCESS.buscar_ficha_no_sei(numero)
    if situacao != "unica" or not numero_ficha:
        chave = "ficha_erro" if situacao == "unica" else f"ficha_{situacao}"
        contadores[chave] += 1
        return

    for processo_id in ids:
        gravar_uma_linha(processo_id, numero_ficha, contadores)


def resolver_colunas(
    df: pd.DataFrame,
    aliases: dict[str, tuple[str, ...]],
    tabela: str,
) -> dict[str, str]:
    """Resolve o nome real da coluna no Access, sem diferenciar maiúsculas."""
    por_lower = {str(coluna).strip().lower(): coluna for coluna in df.columns}
    resolvido: dict[str, str] = {}
    faltando: list[str] = []
    for canonico, nomes in aliases.items():
        encontrado = None
        for nome in nomes:
            if nome.lower() in por_lower:
                encontrado = por_lower[nome.lower()]
                break
        if encontrado is None:
            faltando.append(canonico)
            continue
        resolvido[canonico] = encontrado
    if faltando:
        raise RuntimeError(
            f"Colunas obrigatórias ausentes em {tabela}: {faltando}. "
            f"Colunas no Access: {list(df.columns)}"
        )
    return resolvido


def indexar_requisicoes(df: pd.DataFrame) -> tuple[dict[str, list], int]:
    """Agrupa qtd_licencas pelo número do processo. Linha sem número é contada."""
    colunas = resolver_colunas(df, ALIASES_REQUISICOES, "REQUISICOES")
    grupos: dict[str, list] = {}
    sem_processo = 0
    for _, row in df.iterrows():
        numero = IMPORT_ACCESS.para_texto(row[colunas["processo"]])
        if not numero:
            sem_processo += 1
            continue
        grupos.setdefault(numero, []).append(row[colunas["qtd_licencas"]])
    return grupos, sem_processo


def gozado_para_bool(valor: Any) -> bool:
    """GOZADO vazio ou nulo conta como não usufruído."""
    if isinstance(valor, bool):
        return valor
    if not IMPORT_ACCESS.valor_preenchido(valor):
        return False
    if isinstance(valor, (int, float)):
        return float(valor) != 0
    texto = str(valor).strip().lower()
    return texto in {"1", "-1", "true", "sim", "s", "yes", "verdadeiro"}


def motivo_linha_quinquenio(
    ordem: Optional[int],
    inicio: Optional[date],
    fim: Optional[date],
    status_q: Optional[str],
) -> Optional[str]:
    """Linha que não cabe no SQL fica de fora. As outras do vínculo ainda entram."""
    if ordem is None:
        return "sem_linha"
    if ordem < 0 or ordem > LIMITE_ORDEM_QUINQUENIO:
        return "ordem_fora_do_tipo"
    if inicio is None:
        return "sem_inicio"
    if fim is None:
        return "sem_fim"
    if not status_q:
        return "sem_status"
    if len(status_q) > LIMITE_STATUS_Q:
        return "status_longo"
    return None


def montar_linha_quinquenio(row: pd.Series, colunas: dict[str, str]) -> LinhaQuinquenio:
    ordem = IMPORT_ACCESS.para_int(row[colunas["linha"]])
    inicio = IMPORT_ACCESS.para_data(row[colunas["inicio"]])
    fim = IMPORT_ACCESS.para_data(row[colunas["fim"]])
    status_q = IMPORT_ACCESS.para_texto(row[colunas["status"]])
    justificativa = IMPORT_ACCESS.para_texto(row[colunas["obs"]])
    if justificativa is not None:
        justificativa = justificativa[:LIMITE_JUSTIFICATIVA]
    return LinhaQuinquenio(
        ordem=ordem,
        inicio=inicio,
        fim=fim,
        status_q=status_q,
        justificativa=justificativa,
        usufruida=gozado_para_bool(row[colunas["gozado"]]),
        motivo=motivo_linha_quinquenio(ordem, inicio, fim, status_q),
    )


def indexar_quinquenios(
    df: pd.DataFrame,
) -> tuple[dict[int, list[LinhaQuinquenio]], int]:
    """Agrupa as linhas pelo número SGDP_VINCULOS.vinculo. Sem número, conta e ignora."""
    colunas = resolver_colunas(df, ALIASES_QUINQUENIOS, "QUINQUENIOS_GERAL")
    grupos: dict[int, list[LinhaQuinquenio]] = {}
    sem_vinculo = 0
    for _, row in df.iterrows():
        numero = IMPORT_ACCESS.normalizar_numero_vinculo(row[colunas["vinculo"]])
        if numero is None:
            sem_vinculo += 1
            continue
        grupos.setdefault(numero, []).append(montar_linha_quinquenio(row, colunas))
    return grupos, sem_vinculo


def ler_tabelas_access() -> tuple[dict[str, list], dict[int, list[LinhaQuinquenio]], dict]:
    """SELECT nas duas tabelas, com a transação SQL já fechada."""
    conn = None
    try:
        conn = IMPORT_ACCESS.conectar_access()
        print("Conectado ao MS Access (somente leitura).", flush=True)
        requisicoes = pd.read_sql("SELECT * FROM REQUISICOES", conn)
        quinquenios = pd.read_sql("SELECT * FROM QUINQUENIOS_GERAL", conn)
    finally:
        if conn is not None:
            conn.close()

    indice_requisicoes, sem_processo = indexar_requisicoes(requisicoes)
    indice_quinquenios, sem_vinculo = indexar_quinquenios(quinquenios)
    info = {
        "requisicoes": len(requisicoes),
        "requisicoes_sem_processo": sem_processo,
        "quinquenios": len(quinquenios),
        "quinquenios_access_sem_vinculo": sem_vinculo,
        "vinculos_access": len(indice_quinquenios),
    }
    return indice_requisicoes, indice_quinquenios, info


def meses_da_requisicao(valores: list) -> tuple[Optional[int], str]:
    """Uma REQUISICOES válida vira meses. Zero, várias ou qtd inválida não grava."""
    if not valores:
        return None, "ausente"
    if len(valores) > 1:
        return None, "duplicada"
    qtd_licencas = IMPORT_ACCESS.para_int(valores[0])
    if qtd_licencas is None:
        return None, "invalida"
    return qtd_licencas * 3, "ok"


def aplicar_delta_ranking(
    vinculo_id: Optional[int],
    meses_novos: int,
    meses_anteriores: Any,
    contadores: dict,
) -> None:
    """Soma novo − anterior em meses_usufruidos. Sem linha de ranking, só conta."""
    if vinculo_id is None:
        contadores["ranking_sem_vinculo"] += 1
        return

    ranking = (
        db.session.query(RankingLP)
        .filter(RankingLP.vinculo_id == vinculo_id)
        .first()
    )
    if ranking is None:
        contadores["ranking_pulado"] += 1
        print(f"  [ranking] vinculo_id={vinculo_id}: sem linha, meses do processo seguem", flush=True)
        return

    delta = meses_novos - int(meses_anteriores or 0)
    if delta == 0:
        contadores["ranking_delta_zero"] += 1
        return

    ranking.meses_usufruidos = int(ranking.meses_usufruidos or 0) + delta
    contadores["ranking_delta"] += 1
    print(f"  [ranking] vinculo_id={vinculo_id} delta={delta}", flush=True)


def aplicar_meses(
    processo: ProcessoLP,
    requisicoes: dict[str, list],
    contadores: dict,
) -> bool:
    """Grava meses, ranking e histórico só quando o valor concedido muda."""
    numero = IMPORT_ACCESS.para_texto(processo.processo)
    if not numero:
        contadores["meses_sem_numero"] += 1
        return False

    meses, situacao = meses_da_requisicao(requisicoes.get(numero, []))
    if situacao != "ok" or meses is None:
        contadores[f"meses_{situacao}"] += 1
        return False

    anterior = processo.qtd_meses_concedido
    if anterior == meses:
        contadores["meses_iguais"] += 1
        return False

    processo.qtd_meses_concedido = meses
    aplicar_delta_ranking(processo.vinculo_id, meses, anterior, contadores)
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_SYNC_ACCESS,
            status_id_anterior=None,
            status_id_novo=None,
            dado_anterior={"qtd_meses_concedido": anterior},
            dado_novo={"qtd_meses_concedido": meses},
            processo_lp=processo,
        )
    )
    contadores["meses_alterados"] += 1
    print(
        f"  [meses] processo={numero} id={processo.id} "
        f"qtd_meses_concedido {anterior} -> {meses}",
        flush=True,
    )
    return True


def registro_mais_recente(vinculo_id: int) -> Optional[RegistrosCalculoLp]:
    return (
        db.session.query(RegistrosCalculoLp)
        .filter(RegistrosCalculoLp.vinculo_id_calculado == vinculo_id)
        .order_by(RegistrosCalculoLp.id.desc())
        .first()
    )


def decidir_troca(
    linhas: list[LinhaQuinquenio],
) -> tuple[str, list[LinhaQuinquenio], int]:
    """
    repetida: não troca o vínculo.
    vazio / sem_valida: não apaga o que já está no SQL.
    trocar: devolve só as linhas que cabem.
    """
    if not linhas:
        return "vazio", [], 0

    ordens = [linha.ordem for linha in linhas if linha.ordem is not None]
    if len(ordens) != len(set(ordens)):
        return "repetida", [], 0

    validas = [linha for linha in linhas if linha.motivo is None]
    invalidas = len(linhas) - len(validas)
    if not validas:
        return "sem_valida", [], invalidas

    validas.sort(key=lambda linha: linha.ordem or 0)
    return "trocar", validas, invalidas


def numero_para_access(processo: ProcessoLP, linha: LinhaFila) -> Optional[int]:
    """Número SGDP_VINCULOS.vinculo. A fila já trouxe o da leitura; relê se mudou."""
    if processo.vinculo_id is None:
        return None
    if processo.vinculo_id == linha.vinculo_id:
        return linha.numero_vinculo
    valor = (
        db.session.query(Vinculo.vinculo)
        .filter(Vinculo.id == processo.vinculo_id)
        .scalar()
    )
    return IMPORT_ACCESS.normalizar_numero_vinculo(valor)


def trocar_quinquenios(
    registro: RegistrosCalculoLp,
    vinculo_id: int,
    linhas: list[LinhaQuinquenio],
) -> None:
    """Substitui só os quinquênios deste registro. Registros anteriores ficam."""
    (
        db.session.query(Quinquenios)
        .filter(Quinquenios.registro_id == registro.id)
        .delete(synchronize_session=False)
    )
    for item in linhas:
        db.session.add(
            Quinquenios(
                vinculo_id=vinculo_id,
                ordem_quinquenio=int(item.ordem),
                inicio=item.inicio,
                fim=item.fim,
                status_q=item.status_q or "",
                justificativa=item.justificativa,
                registro_id=registro.id,
                usufruida=item.usufruida,
            )
        )


def aplicar_quinquenios(
    processo: ProcessoLP,
    linha: LinhaFila,
    quinquenios: dict[int, list[LinhaQuinquenio]],
    ja_feitos: set[int],
    contadores: dict,
) -> bool:
    """
    Troca o conjunto uma vez por vínculo.
    A simulação desfaz a gravação, então o controle é em memória.
    """
    if processo.vinculo_id is None:
        contadores["quinquenios_sem_vinculo"] += 1
        return False
    if processo.vinculo_id in ja_feitos:
        contadores["quinquenios_vinculo_ja_tratado"] += 1
        return False

    ja_feitos.add(processo.vinculo_id)
    registro = registro_mais_recente(processo.vinculo_id)
    if registro is None:
        contadores["quinquenios_sem_registro"] += 1
        print(
            f"  [quinquenios] vinculo_id={processo.vinculo_id}: sem registro de cálculo",
            flush=True,
        )
        return False

    numero = numero_para_access(processo, linha)
    linhas_access = quinquenios.get(numero, []) if numero is not None else []
    return gravar_conjunto_quinquenios(processo.vinculo_id, registro, linhas_access, contadores)


def gravar_conjunto_quinquenios(
    vinculo_id: int,
    registro: RegistrosCalculoLp,
    linhas_access: list[LinhaQuinquenio],
    contadores: dict,
) -> bool:
    """Troca o registro ou só conta o pulo. Conjunto vazio não apaga o SQL."""
    situacao, validas, invalidas = decidir_troca(linhas_access)
    if situacao == "repetida":
        contadores["quinquenios_linha_repetida"] += 1
        print(f"  [quinquenios] vinculo_id={vinculo_id}: LINHA repetida", flush=True)
        return False
    if situacao in {"vazio", "sem_valida"}:
        contadores["quinquenios_conjunto_vazio"] += 1
        contadores["quinquenios_linhas_invalidas"] += invalidas
        print(f"  [quinquenios] vinculo_id={vinculo_id}: sem linha válida no Access", flush=True)
        return False

    trocar_quinquenios(registro, vinculo_id, validas)
    contadores["quinquenios_trocados"] += 1
    contadores["quinquenios_linhas"] += len(validas)
    contadores["quinquenios_linhas_invalidas"] += invalidas
    print(
        f"  [quinquenios] vinculo_id={vinculo_id} registro_id={registro.id} "
        f"linhas={len(validas)} invalidas={invalidas}",
        flush=True,
    )
    return True


def sincronizar_uma_linha(
    linha: LinhaFila,
    requisicoes: dict[str, list],
    quinquenios: dict[int, list[LinhaQuinquenio]],
    ja_feitos: set[int],
    contadores: dict,
) -> None:
    """Relê o processo, aplica meses e quinquênios, e conclui esta unidade."""
    processo = (
        db.session.query(ProcessoLP)
        .filter(ProcessoLP.id == linha.processo_id)
        .first()
    )
    if not linha_ainda_vale(processo):
        soltar_leitura()
        contadores["sync_puladas"] += 1
        print(
            f"  [pulada] id={linha.processo_id}: não está mais vigente no status 8",
            flush=True,
        )
        return

    escreveu = aplicar_meses(processo, requisicoes, contadores)
    if aplicar_quinquenios(processo, linha, quinquenios, ja_feitos, contadores):
        escreveu = True
    if not escreveu:
        soltar_leitura()
        return

    try:
        concluir_linha()
    except Exception:
        db.session.rollback()
        raise


def montar_contadores(contagens: dict, grupos: dict[str, list[int]], info_access: dict) -> dict:
    contadores = {
        "lidas": contagens["lidas"],
        "ja_preenchida_leitura": contagens["ja_preenchida_leitura"],
        "sem_numero": contagens["sem_numero"],
        "processos": len(grupos),
        "linhas": sum(len(ids) for ids in grupos.values()),
        "ficha_gravada": 0,
        "ficha_ja_preenchida": 0,
        "puladas": 0,
        "ficha_vazia": 0,
        "ficha_empate": 0,
        "ficha_erro": 0,
        "meses_alterados": 0,
        "meses_iguais": 0,
        "meses_ausente": 0,
        "meses_duplicada": 0,
        "meses_invalida": 0,
        "meses_sem_numero": 0,
        "ranking_delta": 0,
        "ranking_delta_zero": 0,
        "ranking_pulado": 0,
        "ranking_sem_vinculo": 0,
        "quinquenios_trocados": 0,
        "quinquenios_linhas": 0,
        "quinquenios_linhas_invalidas": 0,
        "quinquenios_sem_vinculo": 0,
        "quinquenios_sem_registro": 0,
        "quinquenios_linha_repetida": 0,
        "quinquenios_conjunto_vazio": 0,
        "quinquenios_vinculo_ja_tratado": 0,
        "sync_puladas": 0,
    }
    contadores.update(info_access)
    return contadores


def imprimir_resumo(contadores: dict) -> None:
    print("\n=== Resumo ===")
    print(f"Status 8 vigentes lidos:       {contadores['lidas']}")
    print(f"Ficha já preenchida (leitura): {contadores['ja_preenchida_leitura']}")
    print(f"Sem número de processo:        {contadores['sem_numero']}")
    print(f"Processos na fila da ficha:    {contadores['processos']}")
    print(f"Linhas na fila da ficha:       {contadores['linhas']}")
    print(f"Ficha gravada:                 {contadores['ficha_gravada']}")
    print(f"Ficha já preenchida (gravação):{contadores['ficha_ja_preenchida']}")
    print(f"Puladas na ficha:              {contadores['puladas']}")
    print(f"Ficha sem anexo SUPLIC:        {contadores['ficha_vazia']}")
    print(f"Ficha empate:                  {contadores['ficha_empate']}")
    print(f"Ficha erro SEI:                {contadores['ficha_erro']}")
    print(f"REQUISICOES lidas:             {contadores['requisicoes']}")
    print(f"REQUISICOES sem processo:      {contadores['requisicoes_sem_processo']}")
    print(f"Meses alterados:               {contadores['meses_alterados']}")
    print(f"Meses iguais:                  {contadores['meses_iguais']}")
    print(f"Meses sem REQUISICOES:         {contadores['meses_ausente']}")
    print(f"Meses com REQUISICOES repetida:{contadores['meses_duplicada']}")
    print(f"Meses com qtd_licencas inválida:{contadores['meses_invalida']}")
    print(f"Meses sem número:              {contadores['meses_sem_numero']}")
    print(f"Ranking com delta:             {contadores['ranking_delta']}")
    print(f"Ranking delta zero:            {contadores['ranking_delta_zero']}")
    print(f"Ranking pulado (sem linha):    {contadores['ranking_pulado']}")
    print(f"Ranking sem vínculo:           {contadores['ranking_sem_vinculo']}")
    print(f"QUINQUENIOS_GERAL lidos:       {contadores['quinquenios']}")
    print(f"Vínculos no Access:            {contadores['vinculos_access']}")
    print(f"Quinquênios Access sem vínculo:{contadores['quinquenios_access_sem_vinculo']}")
    print(f"Quinquênios trocados (vínculos):{contadores['quinquenios_trocados']}")
    print(f"Linhas de quinquênio gravadas: {contadores['quinquenios_linhas']}")
    print(f"Linhas de quinquênio inválidas:{contadores['quinquenios_linhas_invalidas']}")
    print(f"Quinquênios sem vínculo:       {contadores['quinquenios_sem_vinculo']}")
    print(f"Quinquênios sem registro:      {contadores['quinquenios_sem_registro']}")
    print(f"Quinquênios com LINHA repetida:{contadores['quinquenios_linha_repetida']}")
    print(f"Quinquênios sem conjunto válido:{contadores['quinquenios_conjunto_vazio']}")
    print(f"Vínculo já tratado na execução:{contadores['quinquenios_vinculo_ja_tratado']}")
    print(f"Puladas na sincronização:      {contadores['sync_puladas']}")
    print(f"SIMULACAO:                     {SIMULACAO}")


def main() -> None:
    load_dotenv()
    IMPORT_ACCESS.autenticar_api()
    grupos, fila, contagens = ler_fila()
    requisicoes, quinquenios, info_access = ler_tabelas_access()
    contadores = montar_contadores(contagens, grupos, info_access)
    print(
        f"Fila da ficha: {contadores['processos']} processos, "
        f"{contadores['linhas']} linhas com ficha vazia "
        f"(status {STATUS_CONCESSAO}, vigentes).",
        flush=True,
    )
    print(
        f"Sincronização: {contagens['lidas']} processos status 8. "
        f"Access: {info_access['requisicoes']} REQUISICOES, "
        f"{info_access['quinquenios']} QUINQUENIOS_GERAL.",
        flush=True,
    )
    print(f"SIMULACAO={SIMULACAO}", flush=True)

    try:
        total_ficha = contadores["processos"]
        for indice, numero in enumerate(sorted(grupos), start=1):
            ids = grupos[numero]
            print(
                f"  [ficha {indice}/{total_ficha}] processo={numero} linhas={len(ids)} ...",
                flush=True,
            )
            processar_numero(numero, ids, contadores)

        ja_feitos: set[int] = set()
        total_sync = len(fila)
        for indice, linha in enumerate(sorted(fila, key=lambda item: item.processo_id), start=1):
            print(
                f"  [sync {indice}/{total_sync}] processo={linha.numero or '-'} "
                f"id={linha.processo_id} ...",
                flush=True,
            )
            sincronizar_uma_linha(linha, requisicoes, quinquenios, ja_feitos, contadores)
    except Exception:
        db.session.rollback()
        raise

    if SIMULACAO:
        print("\nSIMULACAO=True — cada linha fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha gravada foi commitada no SQL Server.")
    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
