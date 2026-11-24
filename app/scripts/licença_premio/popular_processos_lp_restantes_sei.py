"""
Cria ProcessoLP para processos abertos na SUPLIC que ainda não têm linha.

Quem já tem qualquer linha em SGDP_SISTEMA_LP_PROCESSOS fica de fora.
Filtro 2+1 (≥2 GEMOS e ≥1 CORSET) grava status 8; o restante grava status 1.
eventos_json só preenche requerimento e ficha de análise.
analista_id sai do UsuarioAtribuicao da SUPLIC (IdUsuario, sigla, nome).
Sem pessoa única no portal, a linha entra com analista nulo. Não mexe em ranking.

SIMULACAO = True → chama SEI; cada linha faz flush + rollback.
Commit é por linha, depois do SEI, para não segurar lock na consulta.
"""

from __future__ import annotations

import os
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Any, NamedTuple, Optional

from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

DIR_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROJETO = os.path.abspath(os.path.join(DIR_SCRIPT, "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.UsuarioSei import UsuarioSei
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
DELAY_SEI_SEGUNDOS = 0
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
STATUS_CONCESSAO = 8
STATUS_ANALISE = 1
ACAO_HISTORICO = "popular_sei_restantes"
MIN_GEMOS = 2
MIN_CORSET = 1
SIMULACAO = False
AMBIGUO = object()

EVENTOS_JSON_VAZIO = {
    "evento_requerimento": None,
    "evento_despacho_suplic": None,
    "evento_certidao_corset": None,
    "evento_despacho_gemos": None,
    "evento_anexo_gemos": None,
    "evento_ficha_analise": None,
    "evento_despacho_concessorio": None,
    "evento_despacho_indeferido": None,
    "rhnet": {
        "lancado_em": None,
        "resposta_lancamento": None,
        "resultado": None,
        "usuario": None,
        "prints": [],
    },
    "conclusivo": {
        "gerado_em": None,
        "resposta_lancamento": None,
        "resultado": None,
        "usuario": None,
        "link": None,
    },
}


class LeituraDocumentos(NamedTuple):
    passa_filtro: bool
    gemos: int
    corset: int
    requerimento: Optional[str]
    ficha: Optional[str]


@dataclass(frozen=True)
class AtribuicaoSei:
    id_usuario: str
    sigla: str
    nome: str


class ConsultaProcesso(NamedTuple):
    cpf: Optional[str]
    atribuicao: Optional[AtribuicaoSei]
    situacao_analista: str


@dataclass
class IndiceUsuarios:
    por_id_sei: dict
    por_sigla: dict
    por_nome: dict


def api_base_url_sei() -> str:
    """
    Base da API para login + SEI.
    Se API_BASE_URL for localhost, usa produção — SOAP SEI na API local
    da estação responde Acesso negado (IP não cadastrado).
    """
    base = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not base:
        return URL_API_SEI_PRODUCAO
    host = base.lower()
    if "127.0.0.1" in host or "localhost" in host:
        return URL_API_SEI_PRODUCAO
    return base


def autenticar_api() -> None:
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
    print(f"Autenticado na API (JWT): {base}")


def esperar_sei() -> None:
    time.sleep(DELAY_SEI_SEGUNDOS)


def _corpo_resposta(resp) -> dict:
    try:
        body = resp.json() if resp.content else {}
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def post_sei(caminho: str, payload: dict) -> tuple[Optional[dict], Optional[str]]:
    """
    POST autenticado na API SEI. Retorna (body, None) em sucesso de rede,
    ou (None, mensagem) em erro técnico.
    """
    esperar_sei()
    url = f"{api_base_url_sei()}{caminho}"
    try:
        resp = requests_session.post(url, json=payload, timeout=TIMEOUT_SEI_SEGUNDOS)
    except (RequestException, Timeout) as exc:
        return None, str(exc)

    body = _corpo_resposta(resp)
    if resp.status_code in (401, 403):
        return None, f"auth HTTP {resp.status_code}"
    if resp.status_code >= 500:
        tb = str(body.get("traceback") or "")
        if "Acesso negado" in tb:
            return None, "Acesso negado (IP)"
        if body.get("status") == "error":
            return None, str(body.get("message") or f"HTTP {resp.status_code}")
        return None, f"HTTP {resp.status_code}"
    if body.get("status") != "success":
        return None, str(body.get("message") or f"HTTP {resp.status_code}")
    return body, None


def listar_protocolos_suplic() -> list[str]:
    """Lista ProtocoloFormatado atuais na SUPLIC (DataFinal = hoje)."""
    hoje = datetime.now().strftime("%d/%m/%Y")
    body, erro = post_sei(
        "/api/sei_api/listar_processos",
        {"IdUnidade": ID_UNIDADE_SEI, "DataFinal": hoje},
    )
    if erro:
        raise RuntimeError(f"listar_processos falhou: {erro}")
    dados = body.get("data") if body else None
    if not isinstance(dados, list):
        raise RuntimeError("listar_processos: data não é lista")
    vistos: set[str] = set()
    protocolos: list[str] = []
    for item in dados:
        numero = str(item or "").strip()
        if not numero or numero in vistos:
            continue
        vistos.add(numero)
        protocolos.append(numero)
    return protocolos


def numeros_ja_na_tabela() -> set[str]:
    """Qualquer linha de ProcessoLP, vigente ou não. Fecha a leitura."""
    rows = db.session.query(ProcessoLP.processo).distinct().all()
    numeros = {(r[0] or "").strip() for r in rows if r[0]}
    db.session.rollback()
    return numeros


def listar_documentos(processo: str) -> tuple[list[str], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/listar_documentos",
        {"IdUnidade": ID_UNIDADE_SEI, "ProtocoloFormatado": processo},
    )
    if erro:
        return [], erro
    dados = body.get("data") if body else None
    if not isinstance(dados, list):
        return [], "listar_documentos: data inválida"
    docs: list[str] = []
    for item in dados:
        numero = str(item or "").strip()
        if numero:
            docs.append(numero)
    return docs, None


def consultar_documento(protocolo_documento: str) -> tuple[Optional[dict], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/consultar_documento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloDocumento": protocolo_documento,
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


def _texto(valor: Any) -> str:
    return str(valor or "").strip()


def _normalizar_nome(texto: str) -> str:
    """Minúsculas e sem acento, para achar 'anexo' no nome da série."""
    decomposto = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(
        caractere for caractere in decomposto if unicodedata.category(caractere) != "Mn"
    )
    return sem_acento.casefold()


def _sigla_unidade(dados: dict) -> str:
    andamento = dados.get("AndamentoGeracao")
    if not isinstance(andamento, dict):
        return ""
    unidade = andamento.get("Unidade")
    if not isinstance(unidade, dict):
        return ""
    return _texto(unidade.get("Sigla"))


def _numero_documento(dados: dict, protocolo_consulta: str) -> str:
    return (
        _texto(dados.get("DocumentoFormatado"))
        or _texto(dados.get("ProtocoloFormatado"))
        or protocolo_consulta
    )


def _so_digitos(numero: str) -> str:
    return re.sub(r"\D", "", numero or "")


def eh_anexo(dados: dict) -> bool:
    """
    Documento externo. consultar_documento não devolve Tipo; a série ANEXO
    é o anexo. Se Tipo vier, só R entra.
    """
    tipo = _texto(dados.get("Tipo"))
    if tipo:
        return tipo.upper() == "R"
    serie = dados.get("Serie")
    if not isinstance(serie, dict):
        return False
    nome = _texto(serie.get("Nome"))
    return "anexo" in _normalizar_nome(nome)


def data_hora_inclusao(dados: dict) -> Optional[datetime]:
    """AndamentoGeracao.DataHora. Sem data, o documento não disputa o 'primeiro'."""
    andamento = dados.get("AndamentoGeracao")
    if not isinstance(andamento, dict):
        return None
    texto = _texto(andamento.get("DataHora"))
    if not texto:
        return None
    for formato in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S.%f", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    return None


def _primeiro_por_data(itens: list[dict]) -> Optional[str]:
    """Mais antigo com DataHora. Sem data em nenhum, não escolhe."""
    com_data = [item for item in itens if item.get("quando") is not None]
    if not com_data:
        return None
    com_data.sort(key=lambda item: (item["quando"], item["ordem"]))
    return com_data[0]["numero"]


def escolher_eventos(anexos: list[dict]) -> tuple[Optional[str], Optional[str]]:
    """
    Requerimento: primeiro anexo do processo.
    Ficha: primeiro anexo da SUPLIC, pulando o protocolo do requerimento.
    """
    requerimento = _primeiro_por_data(anexos)
    req_norm = _so_digitos(requerimento or "")
    da_suplic = [
        item
        for item in anexos
        if item["suplic"] and _so_digitos(item["numero"]) != req_norm
    ]
    return requerimento, _primeiro_por_data(da_suplic)


def analisar_documentos(processo: str) -> tuple[Optional[LeituraDocumentos], Optional[str]]:
    """
    Lê a árvore inteira. Falha em um documento não usa contagem parcial.
    """
    docs, erro = listar_documentos(processo)
    if erro:
        return None, erro

    gemos = 0
    corset = 0
    anexos: list[dict] = []
    for ordem, protocolo in enumerate(docs):
        dados, erro_doc = consultar_documento(protocolo)
        if erro_doc or dados is None:
            return None, erro_doc or "consultar_documento: data inválida"
        sigla = _sigla_unidade(dados).upper()
        if "GEMOS" in sigla:
            gemos += 1
        if "CORSET" in sigla:
            corset += 1
        if not eh_anexo(dados):
            continue
        numero = _numero_documento(dados, protocolo)
        if not numero:
            continue
        anexos.append(
            {
                "numero": numero,
                "quando": data_hora_inclusao(dados),
                "ordem": ordem,
                "suplic": "SUPLIC" in sigla,
            }
        )

    requerimento, ficha = escolher_eventos(anexos)
    return (
        LeituraDocumentos(
            passa_filtro=gemos >= MIN_GEMOS and corset >= MIN_CORSET,
            gemos=gemos,
            corset=corset,
            requerimento=requerimento,
            ficha=ficha,
        ),
        None,
    )


def formatar_e_validar_cpf(cpf_raw: Any) -> Optional[str]:
    if not cpf_raw:
        return None
    cpf = re.sub(r"\D", "", str(cpf_raw))
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return None

    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[9]):
        return None

    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[10]):
        return None

    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def _texto_limpo(valor: Any) -> str:
    if valor is None:
        return ""
    return " ".join(str(valor).replace("\xa0", " ").split())


def _como_lista(valor: Any) -> list:
    if isinstance(valor, list):
        return valor
    if isinstance(valor, dict):
        return [valor]
    return []


def _id_sei_util(valor: str) -> Optional[int]:
    if not valor.isdigit():
        return None
    numero = int(valor)
    if numero <= 0:
        return None
    return numero


def _unidade_e_suplic(unidade: Any) -> bool:
    if not isinstance(unidade, dict):
        return False
    id_unidade = _texto_limpo(unidade.get("IdUnidade"))
    if not id_unidade.isdigit():
        return False
    return int(id_unidade) == int(ID_UNIDADE_SEI)


def _extrair_atribuicao(dados: dict) -> tuple[Optional[AtribuicaoSei], str]:
    """UsuarioAtribuicao só da unidade 12479. Outra unidade aberta não vale."""
    for item in _como_lista(dados.get("UnidadesProcedimentoAberto")):
        if not isinstance(item, dict) or not _unidade_e_suplic(item.get("Unidade")):
            continue
        usuario = item.get("UsuarioAtribuicao")
        if isinstance(usuario, list):
            usuario = usuario[0] if usuario else None
        if not isinstance(usuario, dict):
            return None, "sem_atribuicao"
        atribuicao = AtribuicaoSei(
            id_usuario=_texto_limpo(usuario.get("IdUsuario")),
            sigla=_texto_limpo(usuario.get("Sigla")),
            nome=_texto_limpo(usuario.get("Nome")),
        )
        if not atribuicao.id_usuario and not atribuicao.sigla and not atribuicao.nome:
            return None, "sem_atribuicao"
        return atribuicao, "atribuido"
    return None, "fora_suplic"


def _cpf_dos_interessados(dados: dict) -> Optional[str]:
    interessados = dados.get("Interessados") or []
    if not isinstance(interessados, list) or not interessados:
        return None
    primeiro = interessados[0] if isinstance(interessados[0], dict) else {}
    return formatar_e_validar_cpf(primeiro.get("Sigla"))


def consultar_processo(processo: str) -> tuple[Optional[ConsultaProcesso], Optional[str]]:
    """Uma consulta: CPF do 1º interessado e a pessoa atribuída na SUPLIC."""
    body, erro = post_sei(
        "/api/sei_api/consultar_procedimento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloProcedimento": processo,
            "SinRetornarAssuntos": "N",
            "SinRetornarInteressados": "S",
            "SinRetornarObservacoes": "N",
            "SinRetornarAndamentoGeracao": "N",
            "SinRetornarAndamentoConclusao": "N",
            "SinRetornarUltimoAndamento": "N",
            "SinRetornarUnidadesProcedimentoAberto": "S",
            "SinRetornarProcedimentosRelacionados": "N",
            "SinRetornarProcedimentosAnexados": "N",
        },
    )
    if erro:
        return None, erro
    dados = body.get("data") if body else None
    if not isinstance(dados, dict):
        return None, "consultar_procedimento: data inválida"
    atribuicao, situacao = _extrair_atribuicao(dados)
    return ConsultaProcesso(_cpf_dos_interessados(dados), atribuicao, situacao), None


def _registrar_indice(mapa: dict, chave: Any, usuario_id: int) -> None:
    if chave is None or chave == "":
        return
    if chave not in mapa:
        mapa[chave] = usuario_id
        return
    if mapa[chave] != usuario_id:
        mapa[chave] = AMBIGUO


def montar_indice_usuarios() -> IndiceUsuarios:
    """Um SELECT. Chave repetida em usuários diferentes fica ambígua. Fecha a leitura."""
    rows = (
        db.session.query(
            Usuario.id,
            Servidor.nome,
            UsuarioSei.usuario_sei_id,
            UsuarioSei.sigla,
        )
        .join(Servidor, Servidor.id == Usuario.servidor_id)
        .outerjoin(UsuarioSei, UsuarioSei.servidor_id == Servidor.id)
        .all()
    )
    indice = IndiceUsuarios(por_id_sei={}, por_sigla={}, por_nome={})
    for usuario_id, nome, id_sei, sigla in rows:
        if id_sei is not None and int(id_sei) > 0:
            _registrar_indice(indice.por_id_sei, int(id_sei), usuario_id)
        _registrar_indice(indice.por_sigla, _texto_limpo(sigla).casefold(), usuario_id)
        _registrar_indice(indice.por_nome, _texto_limpo(nome).casefold(), usuario_id)
    db.session.rollback()
    return indice


def _buscar_usuario(mapa: dict, chave: Any) -> tuple[str, Optional[int]]:
    if chave is None or chave == "" or chave not in mapa:
        return "ausente", None
    valor = mapa[chave]
    if valor is AMBIGUO:
        return "ambiguo", None
    return "ok", valor


def resolver_analista(
    indice: IndiceUsuarios,
    atribuicao: AtribuicaoSei,
) -> tuple[Optional[int], str]:
    """Id do SEI, depois sigla, depois nome. Ambíguo não cai no próximo critério."""
    id_sei = _id_sei_util(atribuicao.id_usuario)
    if id_sei is not None:
        estado, usuario_id = _buscar_usuario(indice.por_id_sei, id_sei)
        if estado == "ok":
            return usuario_id, "id_sei"
        if estado == "ambiguo":
            return None, "ambiguo_id_sei"

    sigla = atribuicao.sigla.casefold()
    if sigla:
        estado, usuario_id = _buscar_usuario(indice.por_sigla, sigla)
        if estado == "ok":
            return usuario_id, "sigla"
        if estado == "ambiguo":
            return None, "ambiguo_sigla"

    nome = atribuicao.nome.casefold()
    if nome:
        estado, usuario_id = _buscar_usuario(indice.por_nome, nome)
        if estado == "ok":
            return usuario_id, "nome"
        if estado == "ambiguo":
            return None, "ambiguo_nome"
    return None, "sem_usuario"


def resolver_vinculo_id(cpf: Optional[str]) -> Optional[int]:
    """Só grava vinculo_id se o CPF tiver exatamente um vínculo no cadastro."""
    if not cpf:
        return None
    servidor = db.session.query(Servidor).filter(Servidor.cpf == cpf).first()
    if servidor is None:
        db.session.rollback()
        return None
    ids = (
        db.session.query(Vinculo.id)
        .filter(Vinculo.servidor_id == servidor.id)
        .order_by(Vinculo.id)
        .all()
    )
    db.session.rollback()
    if len(ids) != 1:
        return None
    return ids[0][0]


def montar_eventos(requerimento: Optional[str], ficha: Optional[str]) -> dict:
    """Schema LP com as outras chaves vazias."""
    eventos = {chave: valor for chave, valor in EVENTOS_JSON_VAZIO.items()}
    eventos["rhnet"] = dict(EVENTOS_JSON_VAZIO["rhnet"])
    eventos["conclusivo"] = dict(EVENTOS_JSON_VAZIO["conclusivo"])
    eventos["rhnet"]["prints"] = []
    eventos["evento_requerimento"] = requerimento
    eventos["evento_ficha_analise"] = ficha
    return eventos


def inserir_processo(
    numero: str,
    vinculo_id: Optional[int],
    analista_id: Optional[int],
    status_id: int,
    requerimento: Optional[str],
    ficha: Optional[str],
    via_analista: str,
    atribuicao: Optional[AtribuicaoSei],
) -> None:
    eventos = montar_eventos(requerimento, ficha)
    processo = ProcessoLP(
        processo=numero,
        vinculo_id=vinculo_id,
        analista_id=analista_id,
        status_id=status_id,
        eventos_json=eventos,
        invalidado=False,
    )
    db.session.add(processo)
    db.session.flush()
    dado_novo = {
        "processo": numero,
        "vinculo_id": vinculo_id,
        "status_id": status_id,
        "analista_id": analista_id,
        "via_analista": via_analista,
        "invalidado": False,
        "evento_requerimento": requerimento,
        "evento_ficha_analise": ficha,
    }
    if atribuicao is not None:
        dado_novo["id_usuario_sei"] = _id_sei_util(atribuicao.id_usuario)
        dado_novo["sigla_sei"] = atribuicao.sigla or None
        dado_novo["nome_sei"] = atribuicao.nome or None
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=None,
            status_id_novo=status_id,
            dado_anterior=None,
            dado_novo=dado_novo,
            processo_lp=processo,
        )
    )


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha, antes da próxima consulta ao SEI."""
    if SIMULACAO:
        db.session.rollback()
        return
    db.session.commit()


def processar_candidato(numero: str, contadores: dict, indice: IndiceUsuarios) -> None:
    """Consulta o SEI sem transação aberta e grava uma linha, ou pula em erro."""
    leitura, erro = analisar_documentos(numero)
    if erro or leitura is None:
        contadores["erro_sei"] += 1
        print(f"      → sei_erro: {erro}", flush=True)
        return

    consulta, erro_proc = consultar_processo(numero)
    if erro_proc or consulta is None:
        contadores["erro_sei"] += 1
        print(f"      → sei_erro (processo): {erro_proc}", flush=True)
        return

    analista_id = None
    via_analista = consulta.situacao_analista
    if consulta.situacao_analista == "atribuido" and consulta.atribuicao is not None:
        analista_id, via_analista = resolver_analista(indice, consulta.atribuicao)

    vinculo_id = resolver_vinculo_id(consulta.cpf)
    status_id = STATUS_CONCESSAO if leitura.passa_filtro else STATUS_ANALISE
    inserir_processo(
        numero,
        vinculo_id,
        analista_id,
        status_id,
        leitura.requerimento,
        leitura.ficha,
        via_analista,
        consulta.atribuicao,
    )
    concluir_linha()

    if status_id == STATUS_CONCESSAO:
        contadores["status_8"] += 1
    else:
        contadores["status_1"] += 1
    if leitura.requerimento:
        contadores["requerimento_preenchido"] += 1
    if leitura.ficha:
        contadores["ficha_preenchida"] += 1
    if vinculo_id is not None:
        contadores["vinculo_preenchido"] += 1
    else:
        contadores["vinculo_null"] += 1
    if analista_id is not None:
        contadores["analista_preenchido"] += 1
    else:
        contadores[via_analista] += 1
    print(
        f"      → status {status_id} (gemos={leitura.gemos}, corset={leitura.corset}, "
        f"requerimento={leitura.requerimento}, ficha={leitura.ficha}, "
        f"vinculo_id={vinculo_id}, analista_id={analista_id}, via={via_analista})",
        flush=True,
    )


def main() -> None:
    load_dotenv()
    autenticar_api()

    contadores = {
        "protocolos_suplic": 0,
        "ja_na_tabela": 0,
        "candidatos": 0,
        "status_8": 0,
        "status_1": 0,
        "erro_sei": 0,
        "requerimento_preenchido": 0,
        "ficha_preenchida": 0,
        "vinculo_preenchido": 0,
        "vinculo_null": 0,
        "analista_preenchido": 0,
        "sem_atribuicao": 0,
        "fora_suplic": 0,
        "sem_usuario": 0,
        "ambiguo_id_sei": 0,
        "ambiguo_sigla": 0,
        "ambiguo_nome": 0,
    }

    print(
        f"SEI IdUnidade={ID_UNIDADE_SEI} @ {api_base_url_sei()} | "
        f"SIMULACAO={SIMULACAO} | delay={DELAY_SEI_SEGUNDOS}s",
        flush=True,
    )

    ja_na_tabela = numeros_ja_na_tabela()
    indice = montar_indice_usuarios()
    protocolos = listar_protocolos_suplic()
    contadores["protocolos_suplic"] = len(protocolos)
    candidatos = [p for p in protocolos if p not in ja_na_tabela]
    contadores["ja_na_tabela"] = sum(1 for p in protocolos if p in ja_na_tabela)
    contadores["candidatos"] = len(candidatos)
    print(f"Protocolos na SUPLIC: {contadores['protocolos_suplic']}", flush=True)
    print(
        f"Já na tabela: {contadores['ja_na_tabela']} | "
        f"Candidatos: {contadores['candidatos']}",
        flush=True,
    )

    for idx, numero in enumerate(candidatos, start=1):
        print(f"  [{idx}/{contadores['candidatos']}] {numero} ...", flush=True)
        try:
            processar_candidato(numero, contadores, indice)
        except Exception:
            db.session.rollback()
            raise

    print("\n=== Resumo ===")
    for chave, valor in contadores.items():
        print(f"{chave}: {valor}")
    print(f"SIMULACAO: {SIMULACAO}")
    print(f"gerado_em: {datetime.now().isoformat(sep=' ', timespec='seconds')}")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
