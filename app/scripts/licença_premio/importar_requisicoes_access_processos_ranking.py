"""
Importa REQUISICOES do Access de cálculo de LP para ProcessoLP + RankingLP.

Access = somente leitura (SELECT / read_sql). Nenhuma mutação no .accdb.
Toda escrita é no SQL Server: SGDP_SISTEMA_LP_PROCESSOS, _RANKING e _HISTORICO.

Filtro: só linhas cuja data_inicio é do ano 2027 (parse de data; fallback
contains "2027"). Demais anos são descartados.

Antes de qualquer upsert (create/update), valida o número do processo na API
SEI (consultar_procedimento, IdUnidade 12479 / SUPLIC). Processo inexistente
ou invisível para a SUPLIC, ou erro técnico após 1 retry: não grava
processo/ranking/histórico; conta no resumo e segue o lote. Cache por número
na execução. SIMULACAO chama o SEI; só o SQL faz rollback.

Mapeamento Access → ProcessoLP:
  processo → processo
  vínculo (número no Access) → resolve SGDP_VINCULOS.vinculo → grava .id;
  se o número não existir → null (ranking skip)
  qtd_licencas → qtd_meses_concedido = qtd_licencas * 3
  evento → eventos_json.evento_requerimento (merge; demais chaves preservadas)
  SEI → eventos_json.evento_ficha_analise, só se a chave estiver vazia:
    anexo da SUPLIC (Tipo R; sem Tipo, série ANEXO); um só já vale;
    vários → o único nome com "Análise"
  tipo → tipo_processo
  data_inicio → data_inicial_gozo
  PROCESSO_APOSENTADORIA → RankingLP.processo_aposentadoria (só se preenchido)

Status (sistemas em paralelo — Access legado e SGDP podem coexistir):
  insert: status_id = 8 (Despacho Concessório), analista_id = null
  update: promove para 8 só se o atual ∈ {1, 5, 6}
  nunca reabre 7 (Indeferido) nem 9+ (RH NET / conclusivo / finalizado)

Ranking — meses_usufruidos (delta idempotente):
  X = qtd_licencas * 3
  delta = X - coalesce(qtd_meses_concedido_antes, 0)
  meses_usufruidos += delta  (aplicado antes de gravar o novo X no processo)
  Sem linha de RankingLP para o vínculo: log + skip (não cria).

Histórico: acao = import_access, usuario_id = null, em create e update.

Transação: o SELECT que decide a ficha fecha antes das chamadas ao SEI.
Cada linha commita (ou dá rollback, se SIMULACAO) ao terminar. O lote não
segura lock enquanto espera o SEI.

SIMULACAO = True por padrão (flush + rollback; não commit).
"""

from __future__ import annotations

import copy
import os
import sys
import unicodedata
from datetime import date, datetime
from typing import Any, Literal, Optional

import pandas as pd
import pyodbc
from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout
from sqlalchemy import text

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP

ACCESS_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\Roberta\Server\CÁLCULO LICENÇA PRÊMIO_server.accdb"
ANO_FILTRO = 2027
STATUS_CONCESSAO = 8
STATUS_PROMOVE_PARA_8 = {1, 5, 6}
ACAO_HISTORICO = "import_access"
SIMULACAO = False
TAMANHO_LOTE_VINCULO = 500
ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
# SOAP SEI só aceita IP do servidor cadastrado. API local (127.0.0.1) → "Acesso negado".
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
ResultadoSei = Literal["ok", "inexistente", "erro"]
SituacaoFicha = Literal["unica", "vazia", "empate", "erro"]
MARCADOR_NOME_FICHA = "analise"
_AVISO_SEI_INEXISTENTE_IMPRESSO = False

EVENTOS_JSON_LP_DEFAULT = {
    "evento_requerimento": None,
    "evento_despacho_suplic": None,
    "evento_certidao_corset": None,
    "evento_despacho_gemos": None,
    "evento_anexo_gemos": None,
    "evento_ficha_analise": None,
    "evento_despacho_concessorio": None,
    "evento_despacho_indeferido": None,
}

QUERY_REQUISICOES = "SELECT * FROM REQUISICOES"

# Aliases case-insensitive → nome canônico usado no script
ALIASES_COLUNAS = {
    "processo": ("processo",),
    "vinculo": ("vinculo", "vinculo_id", "vínculo"),
    "qtd_licencas": ("qtd_licencas", "qtdlicencas", "qtd_licenca"),
    "evento": ("evento",),
    "tipo": ("tipo", "tipo_processo"),
    "data_inicio": ("data_inicio", "datainicio"),
    "processo_aposentadoria": ("processo_aposentadoria", "proc_aposentadoria"),
}


def api_base_url_sei() -> str:
    """
    Base da API para login + consultar_procedimento.
    Se API_BASE_URL for localhost, usa produção — o zeep no PC local
    recebe Fault 'Acesso negado' do SEI (IP não cadastrado no serviço).
    """
    base = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not base:
        return URL_API_SEI_PRODUCAO
    host = base.lower()
    if "127.0.0.1" in host or "localhost" in host:
        return URL_API_SEI_PRODUCAO
    return base


def url_consultar_procedimento() -> str:
    return f"{api_base_url_sei()}/api/sei_api/consultar_procedimento"


def autenticar_api() -> None:
    """
    Obtém JWT e seta Bearer em requests_session.
    consultar_procedimento exige @jwt_required na API SGDP.
    Autentica no mesmo host usado nas consultas SEI.
    """
    if requests_session.headers.get("Authorization"):
        return

    usuario = os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR")
    senha = os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")
    if not usuario or not senha:
        raise RuntimeError(
            "Defina USUARIO_PORTAL_SGDP_DESENVOLVEDOR e "
            "SENHA_PORTAL_SGDP_DESENVOLVEDOR no .env"
        )

    base = api_base_url_sei()
    response = requests_session.post(
        f"{base}/api/login_api/autenticacao",
        json={"username": usuario, "password": senha},
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT_SEI_SEGUNDOS,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("status") == "error" or not data.get("jwt"):
        raise RuntimeError(data.get("message", "Falha na autenticação da API"))
    requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})
    print(f"Autenticado na API (JWT) para consultas SEI: {base}")


def _corpo_resposta(resp) -> dict:
    try:
        body = resp.json() if resp.content else {}
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _mensagem_resposta(body: dict, resp) -> str:
    msg = body.get("message") or body.get("msg") or ""
    if msg:
        return str(msg)[:200]
    texto = (resp.text or "").strip()
    return texto[:200] if texto else f"HTTP {resp.status_code}"


def _imprimir_exemplo_sei_inexistente(numero: str, body: dict, resp) -> None:
    global _AVISO_SEI_INEXISTENTE_IMPRESSO
    if _AVISO_SEI_INEXISTENTE_IMPRESSO:
        return
    _AVISO_SEI_INEXISTENTE_IMPRESSO = True
    print(
        f"  [sei_inexistente] exemplo processo={numero}: "
        f"{_mensagem_resposta(body, resp)}",
        flush=True,
    )


def _consultar_processo_sei_uma_vez(numero: str) -> ResultadoSei:
    """
    Um POST a consultar_procedimento (payload leve, unidade SUPLIC).
    ok = success com IdProcedimento ou protocolo;
    inexistente = falha de negócio SEI / sem identificador;
    erro = timeout, rede, auth (401/403) ou resposta ilegível.
    """
    payload = {
        "IdUnidade": ID_UNIDADE_SEI,
        "ProtocoloProcedimento": numero,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "N",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N",
    }
    try:
        resp = requests_session.post(
            url_consultar_procedimento(),
            json=payload,
            timeout=TIMEOUT_SEI_SEGUNDOS,
        )
    except (RequestException, Timeout) as exc:
        print(f"  [sei_erro] processo={numero}: {exc}", flush=True)
        return "erro"

    body = _corpo_resposta(resp)

    # Sem JWT / token inválido — não confundir com processo inexistente
    if resp.status_code in (401, 403):
        print(
            f"  [sei_erro] processo={numero}: auth HTTP {resp.status_code} "
            f"({_mensagem_resposta(body, resp)})",
            flush=True,
        )
        return "erro"

    # A rota sei_api devolve HTTP 500 em falha SOAP (ex.: processo inexistente)
    if resp.status_code >= 500:
        if body.get("status") == "error":
            tb = str(body.get("traceback") or "")
            if "Acesso negado" in tb:
                print(
                    f"  [sei_erro] processo={numero}: SEI Acesso negado "
                    f"(IP do host da API não cadastrado no serviço — "
                    f"não use API local para SOAP)",
                    flush=True,
                )
                return "erro"
            _imprimir_exemplo_sei_inexistente(numero, body, resp)
            return "inexistente"
        print(
            f"  [sei_erro] processo={numero}: HTTP {resp.status_code} "
            f"({_mensagem_resposta(body, resp)})",
            flush=True,
        )
        return "erro"

    if not body:
        print(
            f"  [sei_erro] processo={numero}: resposta JSON inválida "
            f"(HTTP {resp.status_code})",
            flush=True,
        )
        return "erro"

    if body.get("status") != "success":
        _imprimir_exemplo_sei_inexistente(numero, body, resp)
        return "inexistente"

    dados = body.get("data") or {}
    if not isinstance(dados, dict):
        return "inexistente"

    if (
        dados.get("IdProcedimento")
        or dados.get("ProtocoloProcedimento")
        or dados.get("ProcedimentoFormatado")
        or dados.get("LinkAcesso")
    ):
        return "ok"
    return "inexistente"


def consultar_processo_sei(
    numero: str,
    cache: dict[str, ResultadoSei],
) -> ResultadoSei:
    """
    Valida se o processo existe / é visível pela SUPLIC (12479).
    Usa cache por número; em erro técnico, 1 retry antes de devolver erro.
    """
    if numero in cache:
        return cache[numero]

    resultado = _consultar_processo_sei_uma_vez(numero)
    if resultado == "erro":
        resultado = _consultar_processo_sei_uma_vez(numero)

    cache[numero] = resultado
    return resultado


def conectar_access():
    """Abre conexão somente leitura com o Access de cálculo de LP."""
    conn_string = (
        f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
        f"DBQ={ACCESS_PATH};"
    )
    return pyodbc.connect(conn_string)


def buscar_requisicoes_access() -> pd.DataFrame:
    """Lê a tabela REQUISICOES (SELECT). Não altera o .accdb."""
    conn = None
    try:
        conn = conectar_access()
        print("Conectado ao MS Access (somente leitura).")
        return pd.read_sql(QUERY_REQUISICOES, conn)
    finally:
        if conn:
            conn.close()


def mapa_colunas(df: pd.DataFrame) -> dict[str, str]:
    """Resolve nomes reais das colunas do Access (case-insensitive)."""
    por_lower = {str(c).strip().lower(): c for c in df.columns}
    resolvido: dict[str, str] = {}
    faltando: list[str] = []
    for canonico, aliases in ALIASES_COLUNAS.items():
        encontrado = None
        for alias in aliases:
            if alias.lower() in por_lower:
                encontrado = por_lower[alias.lower()]
                break
        if encontrado is None:
            faltando.append(canonico)
        else:
            resolvido[canonico] = encontrado
    if faltando:
        raise RuntimeError(
            "Colunas obrigatórias ausentes em REQUISICOES: "
            f"{faltando}. Colunas no Access: {list(df.columns)}"
        )
    return resolvido


def normalizar_numero_vinculo(valor):
    """
    Normaliza o número de vínculo do Access (coluna vinculo).
    Remove pontos de milhar: '24.981' -> 24981.
    Não é o SGDP_VINCULOS.id — é o campo SGDP_VINCULOS.vinculo.
    """
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor if valor > 0 else None
    if isinstance(valor, float) and valor == int(valor):
        numero = int(valor)
        return numero if numero > 0 else None

    texto = str(valor).strip().replace(".", "").replace(",", "")
    if not texto.isdigit():
        return None
    numero = int(texto)
    return numero if numero > 0 else None


def valor_preenchido(valor) -> bool:
    if valor is None:
        return False
    if isinstance(valor, float) and pd.isna(valor):
        return False
    if isinstance(valor, str) and not valor.strip():
        return False
    return True


def para_texto(valor) -> Optional[str]:
    if not valor_preenchido(valor):
        return None
    if isinstance(valor, float) and valor == int(valor):
        return str(int(valor))
    texto = str(valor).strip()
    return texto or None


def para_int(valor) -> Optional[int]:
    if not valor_preenchido(valor):
        return None
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return None


def para_data(valor) -> Optional[date]:
    if not valor_preenchido(valor):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    convertido = pd.to_datetime(valor, errors="coerce", dayfirst=True)
    if pd.isna(convertido):
        return None
    return convertido.date()


def data_inicio_eh_2027(valor) -> bool:
    """Ano 2027 por parse de data; fallback: texto contém '2027'."""
    data = para_data(valor)
    if data is not None:
        return data.year == ANO_FILTRO
    if not valor_preenchido(valor):
        return False
    return str(ANO_FILTRO) in str(valor)


def mapa_numero_vinculo_para_id(numeros: list[int]) -> dict[int, int]:
    """
    Resolve número do vínculo (Access / SGDP_VINCULOS.vinculo) → SGDP_VINCULOS.id.

    Se houver mais de uma linha com o mesmo número, prefere ativo
    (data_fim IS NULL) e, em empate, o maior id.
    """
    mapa: dict[int, int] = {}
    unicos = sorted({int(n) for n in numeros if n is not None and not pd.isna(n)})
    if not unicos:
        return mapa

    for inicio in range(0, len(unicos), TAMANHO_LOTE_VINCULO):
        lote = unicos[inicio : inicio + TAMANHO_LOTE_VINCULO]
        placeholders = ", ".join(f":v{i}" for i in range(len(lote)))
        params = {f"v{i}": int(numero) for i, numero in enumerate(lote)}
        query = text(f"""
            SELECT vinculo, id, data_fim
            FROM SGDP_VINCULOS
            WHERE vinculo IN ({placeholders})
        """)
        df = pd.read_sql(query, db.engine, params=params)
        if df.empty:
            continue
        df["vinculo"] = df["vinculo"].astype(int)
        df["id"] = df["id"].astype(int)
        df["_ativo"] = df["data_fim"].isna().astype(int)
        df = df.sort_values(
            by=["vinculo", "_ativo", "id"],
            ascending=[True, False, False],
        )
        for numero, grupo in df.groupby("vinculo", sort=False):
            mapa[int(numero)] = int(grupo.iloc[0]["id"])
    return mapa


def merge_eventos_requerimento(eventos_atuais: Any, evento: Optional[str]) -> dict:
    """Atualiza só evento_requerimento; preserva demais chaves."""
    if isinstance(eventos_atuais, dict):
        base = copy.deepcopy(eventos_atuais)
    else:
        base = copy.deepcopy(EVENTOS_JSON_LP_DEFAULT)
    for chave, padrao in EVENTOS_JSON_LP_DEFAULT.items():
        base.setdefault(chave, padrao)
    base["evento_requerimento"] = evento
    return base


def montar_eventos_json(
    eventos_atuais: Any,
    evento: Optional[str],
    ficha: Optional[str],
) -> dict:
    """
    Merge do requerimento (coluna do Access) e, se a chave estiver vazia,
    de evento_ficha_analise.
    """
    base = merge_eventos_requerimento(eventos_atuais, evento)
    if ficha and para_texto(base.get("evento_ficha_analise")) is None:
        base["evento_ficha_analise"] = ficha
    return base


def ficha_esta_preenchida(eventos_atuais: Any) -> bool:
    if not isinstance(eventos_atuais, dict):
        return False
    return para_texto(eventos_atuais.get("evento_ficha_analise")) is not None


def _texto_sei(valor: Any) -> Optional[str]:
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto or texto.lower() == "none":
        return None
    return texto


def _normalizar_nome(texto: str) -> str:
    """Minúsculas e sem acento, para achar 'Análise' no nome do documento."""
    decomposto = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(
        caractere for caractere in decomposto if unicodedata.category(caractere) != "Mn"
    )
    return sem_acento.casefold()


def classificar_anexos_ficha(
    candidatos: list[tuple[str, str]],
) -> tuple[Optional[str], Literal["unica", "vazia", "empate"]]:
    """
    Um anexo da SUPLIC vale. Vários: o único cujo nome contém 'Análise'.
    Zero ou empate não escolhe número.
    """
    if not candidatos:
        return None, "vazia"
    if len(candidatos) == 1:
        return candidatos[0][0], "unica"
    com_analise = [
        numero
        for numero, nome in candidatos
        if MARCADOR_NOME_FICHA in _normalizar_nome(nome)
    ]
    if len(com_analise) == 1:
        return com_analise[0], "unica"
    return None, "empate"


def _erro_tecnico_sei(erro: str) -> bool:
    texto = erro.lower()
    return (
        "auth http" in texto
        or "json inválida" in texto
        or "timeout" in texto
        or "timed out" in texto
        or "connection" in texto
    )


def _post_sei_uma_vez(caminho: str, payload: dict) -> tuple[Optional[dict], Optional[str]]:
    url = f"{api_base_url_sei()}{caminho}"
    try:
        resp = requests_session.post(url, json=payload, timeout=TIMEOUT_SEI_SEGUNDOS)
    except (RequestException, Timeout) as exc:
        return None, str(exc)

    body = _corpo_resposta(resp)
    if resp.status_code in (401, 403):
        return None, f"auth HTTP {resp.status_code}"
    if not body:
        return None, f"resposta JSON inválida (HTTP {resp.status_code})"
    if body.get("status") != "success":
        return None, _mensagem_resposta(body, resp)
    return body, None


def post_sei(caminho: str, payload: dict) -> tuple[Optional[dict], Optional[str]]:
    """POST na API SEI. Repete uma vez só em falha de transporte ou auth."""
    body, erro = _post_sei_uma_vez(caminho, payload)
    if erro is None:
        return body, None
    if not _erro_tecnico_sei(erro):
        return None, erro
    return _post_sei_uma_vez(caminho, payload)


def listar_documentos_processo(numero: str) -> tuple[Optional[list[str]], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/listar_documentos",
        {"IdUnidade": ID_UNIDADE_SEI, "ProtocoloFormatado": numero},
    )
    if erro:
        return None, erro
    dados = body.get("data") if body else None
    if not isinstance(dados, list):
        return None, "listar_documentos: data inválida"
    documentos = []
    for item in dados:
        protocolo = _texto_sei(item)
        if protocolo:
            documentos.append(protocolo)
    return documentos, None


def consultar_documento_ficha(protocolo: str) -> tuple[Optional[dict], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/consultar_documento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloDocumento": protocolo,
            "SinRetornarAndamentoGeracao": "S",
            "SinRetornarAssinaturas": "N",
            "SinRetornarPublicacao": "N",
            "SinRetornarCampos": "N",
            "SinRetornarBlocos": "N",
        },
    )
    if erro:
        return None, erro
    dados = body.get("data") if body else None
    if not isinstance(dados, dict):
        return None, "consultar_documento: data inválida"
    return dados, None


def _sigla_unidade(dados: dict) -> str:
    andamento = dados.get("AndamentoGeracao")
    if not isinstance(andamento, dict):
        return ""
    unidade = andamento.get("Unidade")
    if not isinstance(unidade, dict):
        return ""
    return _texto_sei(unidade.get("Sigla")) or ""


def _nome_visivel_documento(dados: dict) -> str:
    """Nome da árvore; se vazio, nome da série."""
    arvore = _texto_sei(dados.get("NomeArvore"))
    if arvore:
        return arvore
    serie = dados.get("Serie")
    if isinstance(serie, dict):
        return _texto_sei(serie.get("Nome")) or ""
    return ""


def _numero_documento(dados: dict, protocolo_consulta: str) -> str:
    return (
        _texto_sei(dados.get("DocumentoFormatado"))
        or _texto_sei(dados.get("ProtocoloFormatado"))
        or protocolo_consulta
    )


def _serie_eh_anexo(dados: dict) -> bool:
    """consultar_documento não devolve Tipo. A série ANEXO é o anexo externo."""
    serie = dados.get("Serie")
    if not isinstance(serie, dict):
        return False
    nome = _texto_sei(serie.get("Nome")) or ""
    return "anexo" in _normalizar_nome(nome)


def _eh_anexo_suplic(dados: dict) -> bool:
    """Anexo incluído na SUPLIC. Com Tipo, exige R; sem Tipo, exige série ANEXO."""
    if "SUPLIC" not in _sigla_unidade(dados).upper():
        return False
    tipo = _texto_sei(dados.get("Tipo"))
    if tipo is not None:
        return tipo.upper() == "R"
    return _serie_eh_anexo(dados)


def buscar_ficha_no_sei(numero: str) -> tuple[Optional[str], SituacaoFicha]:
    """
    Anexo da SUPLIC. Tipo R quando a consulta traz Tipo; senão, série ANEXO.
    Falha ao listar ou ao consultar um documento não escolhe candidato parcial.
    """
    documentos, erro = listar_documentos_processo(numero)
    if erro:
        print(f"  [ficha_erro] processo={numero}: {erro}", flush=True)
        return None, "erro"

    candidatos: list[tuple[str, str]] = []
    for protocolo in documentos or []:
        dados, erro_doc = consultar_documento_ficha(protocolo)
        if erro_doc:
            print(
                f"  [ficha_erro] processo={numero} documento={protocolo}: {erro_doc}",
                flush=True,
            )
            return None, "erro"
        if dados is None or not _eh_anexo_suplic(dados):
            continue
        candidatos.append(
            (_numero_documento(dados, protocolo), _nome_visivel_documento(dados))
        )

    numero_ficha, situacao = classificar_anexos_ficha(candidatos)
    if situacao == "vazia":
        print(f"  [ficha_vazia] processo={numero}: nenhum anexo da SUPLIC", flush=True)
    elif situacao == "empate":
        print(f"  [ficha_empate] processo={numero}: mais de um anexo da SUPLIC", flush=True)
    return numero_ficha, situacao


def resolver_ficha_para_gravar(
    numero: str,
    eventos_atuais: Any,
    cache: dict[str, tuple[Optional[str], SituacaoFicha]],
    contadores: dict,
) -> Optional[str]:
    """
    Número da ficha para gravar, ou None.
    Chave já preenchida não consulta o SEI e não devolve número (não sobrescreve).
    """
    if ficha_esta_preenchida(eventos_atuais):
        contadores["ficha_ja_preenchida"] += 1
        return None

    if numero not in cache:
        cache[numero] = buscar_ficha_no_sei(numero)
    numero_ficha, situacao = cache[numero]

    if situacao == "erro":
        contadores["ficha_erro"] += 1
        return None
    if situacao == "vazia":
        contadores["ficha_vazia"] += 1
        return None
    if situacao == "empate":
        contadores["ficha_empate"] += 1
        return None

    contadores["ficha_gravada"] += 1
    print(f"  [ficha] processo={numero} evento_ficha_analise={numero_ficha}", flush=True)
    return numero_ficha


def para_json(valor: Any) -> Any:
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {str(k): para_json(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [para_json(item) for item in valor]
    return valor


def ler_campos(processo: ProcessoLP, campos: tuple[str, ...]) -> dict:
    return {campo: para_json(getattr(processo, campo)) for campo in campos}


def recortar_diferencas(antes: dict, depois: dict) -> tuple[Optional[dict], Optional[dict]]:
    anterior: dict = {}
    novo: dict = {}
    for chave in sorted(set(antes) | set(depois)):
        va = para_json(antes.get(chave))
        vd = para_json(depois.get(chave))
        if chave == "eventos_json":
            mapa_a = va if isinstance(va, dict) else {}
            mapa_d = vd if isinstance(vd, dict) else {}
            ea: dict = {}
            ed: dict = {}
            for sub in sorted(set(mapa_a) | set(mapa_d)):
                if mapa_a.get(sub) != mapa_d.get(sub):
                    ea[sub] = mapa_a.get(sub)
                    ed[sub] = mapa_d.get(sub)
            if ea or ed:
                anterior["eventos_json"] = ea
                novo["eventos_json"] = ed
            continue
        if va != vd:
            anterior[chave] = va
            novo[chave] = vd
    if not anterior and not novo:
        return None, None
    return anterior, novo


CAMPOS_HISTORICO = (
    "processo",
    "vinculo_id",
    "qtd_meses_concedido",
    "status_id",
    "analista_id",
    "tipo_processo",
    "data_inicial_gozo",
    "eventos_json",
)


def registrar_historico(
    processo_lp: ProcessoLP,
    dado_anterior: Optional[dict],
    dado_novo: Optional[dict],
    status_id_anterior: Optional[int],
    status_id_novo: Optional[int],
) -> None:
    linha = ProcessoLpHistorico(
        usuario_id=None,
        acao=ACAO_HISTORICO,
        status_id_anterior=status_id_anterior,
        status_id_novo=status_id_novo,
        dado_anterior=dado_anterior,
        dado_novo=dado_novo,
        processo_lp=processo_lp,
    )
    db.session.add(linha)


def buscar_processo_vigente(numero: str) -> Optional[ProcessoLP]:
    return (
        db.session.query(ProcessoLP)
        .filter(
            ProcessoLP.processo == numero,
            ProcessoLP.invalidado == False,  # noqa: E712
        )
        .order_by(ProcessoLP.id.desc())
        .first()
    )


def buscar_ranking(vinculo_id: int) -> Optional[RankingLP]:
    return (
        db.session.query(RankingLP)
        .filter(RankingLP.vinculo_id == vinculo_id)
        .first()
    )


def aplicar_ranking(
    vinculo_id: Optional[int],
    x_meses: int,
    qtd_antes: int,
    processo_aposentadoria: Optional[str],
    contadores: dict,
) -> None:
    if vinculo_id is None:
        contadores["ranking_sem_vinculo"] += 1
        return

    ranking = buscar_ranking(vinculo_id)
    if ranking is None:
        print(f"  [ranking skip] vinculo_id={vinculo_id} sem linha em RankingLP")
        contadores["ranking_skip"] += 1
        return

    delta = x_meses - qtd_antes
    if delta != 0:
        ranking.meses_usufruidos = int(ranking.meses_usufruidos or 0) + delta
        contadores["ranking_delta"] += 1
        contadores["soma_deltas"] += delta
    else:
        contadores["ranking_delta_zero"] += 1

    if processo_aposentadoria is not None:
        ranking.processo_aposentadoria = processo_aposentadoria[:25]
        contadores["ranking_aposentadoria"] += 1

    contadores["ranking_ok"] += 1


def soltar_leitura() -> None:
    """Fecha a transação do SELECT. A próxima chamada ao SEI não segura lock."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha, antes da próxima consulta ao SEI."""
    if SIMULACAO:
        db.session.rollback()
        return
    db.session.commit()


def processar_linha(
    row: pd.Series,
    colunas: dict[str, str],
    contadores: dict,
    numero_para_id: dict[int, int],
    cache_sei: dict[str, ResultadoSei],
    cache_ficha: dict[str, tuple[Optional[str], SituacaoFicha]],
) -> None:
    numero = para_texto(row[colunas["processo"]])
    if not numero:
        contadores["sem_processo"] += 1
        return

    resultado_sei = consultar_processo_sei(numero, cache_sei)
    if resultado_sei == "ok":
        contadores["sei_ok"] += 1
    elif resultado_sei == "inexistente":
        contadores["sei_inexistente"] += 1
        print(f"  [sei_inexistente] processo={numero} — skip (sem upsert)", flush=True)
        return
    else:
        contadores["sei_erro"] += 1
        print(f"  [sei_erro] processo={numero} — skip (sem upsert)", flush=True)
        return

    numero_vinculo = normalizar_numero_vinculo(row[colunas["vinculo"]])
    vinculo_id = None
    if numero_vinculo is None:
        contadores["sem_vinculo"] += 1
    else:
        vinculo_id = numero_para_id.get(numero_vinculo)
        if vinculo_id is None:
            print(
                f"  [vinculo inexistente] processo={numero} "
                f"vinculo={numero_vinculo} — processo segue sem vínculo"
            )
            contadores["vinculo_inexistente"] += 1

    qtd_licencas = para_int(row[colunas["qtd_licencas"]])
    if qtd_licencas is None:
        contadores["sem_qtd_licencas"] += 1
        print(f"  [skip] processo={numero}: qtd_licencas inválida")
        return

    x_meses = qtd_licencas * 3
    evento = para_texto(row[colunas["evento"]])
    tipo = para_texto(row[colunas["tipo"]])
    if tipo is not None:
        tipo = tipo[:20]
    data_gozo = para_data(row[colunas["data_inicio"]])
    if data_gozo is None and valor_preenchido(row[colunas["data_inicio"]]):
        # Fallback textual do filtro 2027: linha passou pelo contains — não inventa data.
        contadores["data_gozo_nao_parseada"] += 1
    aposentadoria = para_texto(row[colunas["processo_aposentadoria"]])

    existente = buscar_processo_vigente(numero)
    eventos_para_decidir = (
        copy.deepcopy(existente.eventos_json)
        if existente is not None and isinstance(existente.eventos_json, dict)
        else None
    )
    soltar_leitura()

    ficha = resolver_ficha_para_gravar(
        numero, eventos_para_decidir, cache_ficha, contadores
    )

    try:
        _gravar_linha(
            numero=numero,
            vinculo_id=vinculo_id,
            x_meses=x_meses,
            evento=evento,
            tipo=tipo,
            data_gozo=data_gozo,
            aposentadoria=aposentadoria,
            ficha=ficha,
            contadores=contadores,
        )
        concluir_linha()
    except Exception:
        db.session.rollback()
        raise


def _gravar_linha(
    numero: str,
    vinculo_id: Optional[int],
    x_meses: int,
    evento: Optional[str],
    tipo: Optional[str],
    data_gozo: Optional[date],
    aposentadoria: Optional[str],
    ficha: Optional[str],
    contadores: dict,
) -> None:
    """Upsert de uma linha. A transação fica aberta só durante esta escrita."""
    existente = buscar_processo_vigente(numero)
    eventos_atuais = existente.eventos_json if existente is not None else None
    eventos = montar_eventos_json(eventos_atuais, evento, ficha)

    if existente is None:
        processo = ProcessoLP(
            processo=numero,
            vinculo_id=vinculo_id,
            qtd_meses_concedido=x_meses,
            analista_id=None,
            status_id=STATUS_CONCESSAO,
            eventos_json=eventos,
            tipo_processo=tipo,
            data_inicial_gozo=data_gozo,
            invalidado=False,
        )
        db.session.add(processo)
        db.session.flush()
        registrar_historico(
            processo_lp=processo,
            dado_anterior=None,
            dado_novo=ler_campos(processo, CAMPOS_HISTORICO),
            status_id_anterior=None,
            status_id_novo=STATUS_CONCESSAO,
        )
        aplicar_ranking(
            vinculo_id=vinculo_id,
            x_meses=x_meses,
            qtd_antes=0,
            processo_aposentadoria=aposentadoria,
            contadores=contadores,
        )
        contadores["criados"] += 1
        return

    antes = ler_campos(existente, CAMPOS_HISTORICO)
    status_anterior = existente.status_id
    qtd_antes = int(existente.qtd_meses_concedido or 0)

    aplicar_ranking(
        vinculo_id=vinculo_id if vinculo_id is not None else existente.vinculo_id,
        x_meses=x_meses,
        qtd_antes=qtd_antes,
        processo_aposentadoria=aposentadoria,
        contadores=contadores,
    )

    existente.vinculo_id = vinculo_id if vinculo_id is not None else existente.vinculo_id
    existente.qtd_meses_concedido = x_meses
    existente.tipo_processo = tipo if tipo is not None else existente.tipo_processo
    existente.data_inicial_gozo = data_gozo if data_gozo is not None else existente.data_inicial_gozo
    existente.eventos_json = eventos

    status_novo = status_anterior
    if status_anterior in STATUS_PROMOVE_PARA_8:
        existente.status_id = STATUS_CONCESSAO
        status_novo = STATUS_CONCESSAO
        contadores["status_promovido"] += 1
    else:
        contadores["status_preservado"] += 1

    depois = ler_campos(existente, CAMPOS_HISTORICO)
    dado_anterior, dado_novo = recortar_diferencas(antes, depois)
    if dado_anterior is not None or dado_novo is not None or status_anterior != status_novo:
        registrar_historico(
            processo_lp=existente,
            dado_anterior=dado_anterior,
            dado_novo=dado_novo,
            status_id_anterior=status_anterior if status_anterior != status_novo else None,
            status_id_novo=status_novo if status_anterior != status_novo else None,
        )
        contadores["atualizados"] += 1
    else:
        contadores["sem_mudanca"] += 1


def imprimir_resumo(contadores: dict) -> None:
    print("\n=== Resumo ===")
    print(f"Lidas no Access:              {contadores['lidas']}")
    print(f"Fora do filtro {ANO_FILTRO}:       {contadores['fora_filtro']}")
    print(f"No filtro {ANO_FILTRO}:            {contadores['no_filtro']}")
    print(f"Sem número de processo:       {contadores['sem_processo']}")
    print(f"SEI ok:                       {contadores['sei_ok']}")
    print(f"SEI inexistente / invisível:  {contadores['sei_inexistente']}")
    print(f"SEI erro técnico:             {contadores['sei_erro']}")
    print(f"Sem vínculo (normalização):   {contadores['sem_vinculo']}")
    print(f"Vínculo inexistente no SQL:   {contadores['vinculo_inexistente']}")
    print(f"Sem qtd_licencas:             {contadores['sem_qtd_licencas']}")
    print(f"data_inicio não parseada:     {contadores['data_gozo_nao_parseada']}")
    print(f"Processos criados:            {contadores['criados']}")
    print(f"Processos atualizados:        {contadores['atualizados']}")
    print(f"Sem mudança (update):         {contadores['sem_mudanca']}")
    print(f"Status promovido → 8:         {contadores['status_promovido']}")
    print(f"Status preservado:            {contadores['status_preservado']}")
    print(f"Ranking ok:                   {contadores['ranking_ok']}")
    print(f"Ranking skip (sem linha):     {contadores['ranking_skip']}")
    print(f"Ranking sem vínculo:          {contadores['ranking_sem_vinculo']}")
    print(f"Ranking com delta ≠ 0:        {contadores['ranking_delta']}")
    print(f"Ranking delta 0:              {contadores['ranking_delta_zero']}")
    print(f"Soma dos deltas:              {contadores['soma_deltas']}")
    print(f"processo_aposentadoria set:   {contadores['ranking_aposentadoria']}")
    print(f"Ficha gravada:                {contadores['ficha_gravada']}")
    print(f"Ficha já preenchida:          {contadores['ficha_ja_preenchida']}")
    print(f"Ficha sem anexo SUPLIC:       {contadores['ficha_vazia']}")
    print(f"Ficha empate:                 {contadores['ficha_empate']}")
    print(f"Ficha erro SEI:               {contadores['ficha_erro']}")
    print(f"SIMULACAO:                    {SIMULACAO}")


def main():
    load_dotenv()
    autenticar_api()
    contadores = {
        "lidas": 0,
        "fora_filtro": 0,
        "no_filtro": 0,
        "sem_processo": 0,
        "sei_ok": 0,
        "sei_inexistente": 0,
        "sei_erro": 0,
        "sem_vinculo": 0,
        "vinculo_inexistente": 0,
        "sem_qtd_licencas": 0,
        "data_gozo_nao_parseada": 0,
        "criados": 0,
        "atualizados": 0,
        "sem_mudanca": 0,
        "status_promovido": 0,
        "status_preservado": 0,
        "ranking_ok": 0,
        "ranking_skip": 0,
        "ranking_sem_vinculo": 0,
        "ranking_delta": 0,
        "ranking_delta_zero": 0,
        "soma_deltas": 0,
        "ranking_aposentadoria": 0,
        "ficha_gravada": 0,
        "ficha_ja_preenchida": 0,
        "ficha_vazia": 0,
        "ficha_empate": 0,
        "ficha_erro": 0,
    }
    cache_sei: dict[str, ResultadoSei] = {}
    cache_ficha: dict[str, tuple[Optional[str], SituacaoFicha]] = {}

    df = buscar_requisicoes_access()
    contadores["lidas"] = len(df)
    print(f"Linhas lidas em REQUISICOES: {contadores['lidas']}")
    if df.empty:
        imprimir_resumo(contadores)
        return

    colunas = mapa_colunas(df)
    print(f"Colunas mapeadas: {colunas}")

    mascara_2027 = df[colunas["data_inicio"]].apply(data_inicio_eh_2027)
    df_ano = df[mascara_2027].copy()
    contadores["no_filtro"] = len(df_ano)
    contadores["fora_filtro"] = contadores["lidas"] - contadores["no_filtro"]
    print(f"Após filtro {ANO_FILTRO}: {contadores['no_filtro']} (descartadas: {contadores['fora_filtro']})")

    # Não usar Series.apply: pandas promove None → NaN e quebra o int().
    numeros_candidatos = []
    for valor in df_ano[colunas["vinculo"]].tolist():
        numero_vinculo = normalizar_numero_vinculo(valor)
        if numero_vinculo is not None:
            numeros_candidatos.append(numero_vinculo)
    numero_para_id = mapa_numero_vinculo_para_id(numeros_candidatos)
    print(
        f"Números de vínculo candidatos: {len(set(numeros_candidatos))} | "
        f"resolvidos via SGDP_VINCULOS.vinculo → id: {len(numero_para_id)}"
    )

    total_filtro = len(df_ano)
    print(
        f"Validação SEI: IdUnidade={ID_UNIDADE_SEI} "
        f"({url_consultar_procedimento()})"
    )
    print(
        f"Consultando SEI para {total_filtro} linhas "
        f"(sequencial; timeout {TIMEOUT_SEI_SEGUNDOS}s; progresso a cada linha)...",
        flush=True,
    )

    try:
        for idx, (_, row) in enumerate(df_ano.iterrows(), start=1):
            numero_preview = para_texto(row[colunas["processo"]]) or "?"
            print(
                f"  [{idx}/{total_filtro}] processo={numero_preview} ...",
                flush=True,
            )
            processar_linha(
                row, colunas, contadores, numero_para_id, cache_sei, cache_ficha
            )
            print(
                f"      → ok={contadores['sei_ok']} "
                f"inexist={contadores['sei_inexistente']} "
                f"erro={contadores['sei_erro']} "
                f"ficha={contadores['ficha_gravada']} "
                f"cache={len(cache_sei)}",
                flush=True,
            )

        if SIMULACAO:
            print("\nSIMULACAO=True — cada linha fez rollback (nada gravado no SQL Server).")
        else:
            print("\nCada linha foi commitada no SQL Server.")
    except Exception:
        db.session.rollback()
        raise

    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
