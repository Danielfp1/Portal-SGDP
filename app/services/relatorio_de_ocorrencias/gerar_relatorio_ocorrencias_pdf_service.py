from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.services.relatorio_de_ocorrencias.pdf_builder import GRUPOS_ORDEM, build_relatorio_ocorrencias_pdf
from app.services.relatorio_de_ocorrencias.relatorio_de_ocorrencias import (
    buscar_dados_do_servidor_api,
    buscar_ocorrencias_api,
)


@dataclass
class ResultadoGeracaoPdf:
    ok: bool
    pdf_bytes: bytes | None = None
    erro_body: dict | None = None
    status_code: int = 200
    filename: str | None = None


def _response_json(response):
    try:
        return response.json()
    except Exception:
        return {}


def _safe_int(value, default=-1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_date_flex(value):
    if not value:
        return None
    if isinstance(value, date):
        return value

    texto = str(value).strip()
    formatos = ("%d/%m/%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S")
    for fmt in formatos:
        try:
            return datetime.strptime(texto[:19], fmt).date()
        except ValueError:
            continue
    return None


def _format_date_br(value):
    data = _parse_date_flex(value)
    return data.strftime("%d/%m/%Y") if data else "-"


def _anos_e_meses(data_inicio: date, data_referencia: date | None = None) -> str:
    """Anos e meses entre duas datas; referência default = hoje."""
    if not data_inicio:
        return "-"
    if data_referencia is None:
        data_referencia = date.today()
    anos = data_referencia.year - data_inicio.year
    meses = data_referencia.month - data_inicio.month
    if data_referencia.day < data_inicio.day:
        meses -= 1
    if meses < 0:
        anos -= 1
        meses += 12
    return f"{anos} anos e {meses} meses"


def _montar_cabecalho_servidor(vinculo_id, dados_servidor=None):
    vinculos_data = dados_servidor or {}

    if vinculos_data.get("status") != "success":
        raise ValueError("Falha ao buscar dados do servidor para montar o cabeçalho do PDF.")

    servidor_obj = vinculos_data.get("dados_do_servidor")
    vinculos = vinculos_data.get("vinculos")

    if not isinstance(servidor_obj, dict):
        raise ValueError("Servidor não encontrado para o CPF informado.")
    if not isinstance(vinculos, list):
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos' ausente ou inválido.")

    vinculo_match = next((v for v in vinculos if str(v.get("vinculo_id")) == str(vinculo_id)), None)
    if not isinstance(vinculo_match, dict):
        raise ValueError("Vínculo informado não foi encontrado para o CPF informado.")

    nome_servidor = servidor_obj.get("nome")
    if not nome_servidor:
        raise ValueError("Resposta inválida da API de servidor: campo 'dados_do_servidor.nome' ausente.")

    sexo_raw = servidor_obj.get("sexo")
    if sexo_raw == "M":
        sexo = "Masculino"
    elif sexo_raw == "F":
        sexo = "Feminino"
    elif isinstance(sexo_raw, str) and sexo_raw.strip():
        sexo = str(sexo_raw)
    else:
        raise ValueError("Resposta inválida da API de servidor: campo 'dados_do_servidor.sexo' ausente.")

    idade = servidor_obj.get("idade")
    if idade is None:
        raise ValueError("Resposta inválida da API de servidor: campo 'dados_do_servidor.idade' ausente.")

    cpf = servidor_obj.get("cpf")
    if not cpf:
        raise ValueError("Resposta inválida da API de servidor: campo 'dados_do_servidor.cpf' ausente.")

    cargo = vinculo_match.get("nome_cargo")
    if not cargo:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.nome_cargo' ausente.")

    numero_vinculo = vinculo_match.get("vinculo_num")
    if numero_vinculo in (None, ""):
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.vinculo_num' ausente.")

    data_inicio = vinculo_match.get("data_inicio")
    if not data_inicio:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.data_inicio' ausente.")

    data_inicio_dt = _parse_date_flex(data_inicio)
    if not data_inicio_dt:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.data_inicio' inválido.")

    tempo_servico = _anos_e_meses(data_inicio_dt)

    data_inicio_funcao_raw = vinculo_match.get("data_inicio_funcao")
    data_inicio_funcao_dt = _parse_date_flex(data_inicio_funcao_raw) if data_inicio_funcao_raw else None
    data_inicio_funcao_br = _format_date_br(data_inicio_funcao_raw) if data_inicio_funcao_raw else "-"
    tempo_na_funcao = _anos_e_meses(data_inicio_funcao_dt) if data_inicio_funcao_dt else "-"

    lotacao = vinculo_match.get("lotacao")
    if not lotacao:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.lotacao' ausente.")

    funcao = vinculo_match.get("funcao") or "-"

    return {
        "nome_servidor": nome_servidor,
        "sexo": sexo,
        "cargo": cargo,
        "numero_vinculo": numero_vinculo,
        "data_inicio": _format_date_br(data_inicio),
        "idade": idade,
        "tempo_de_servico": tempo_servico,
        "cpf": cpf,
        "gerado_em": f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        "lotacao": lotacao,
        "funcao": funcao,
        "data_inicio_funcao": data_inicio_funcao_br,
        "tempo_na_funcao": tempo_na_funcao,
        "tipo_grupo_cargo": vinculo_match.get("tipo_grupo_cargo"),
    }


def _erro(message: str, status_code: int = 400) -> ResultadoGeracaoPdf:
    return ResultadoGeracaoPdf(
        ok=False,
        erro_body={"status": "error", "message": message},
        status_code=status_code,
    )


def gerar_pdf_ocorrencias(payload: dict) -> ResultadoGeracaoPdf:
    cpf = (payload.get("cpf") or "").strip()
    vinculo_id = payload.get("vinculo_id")
    data_inicio = payload.get("data_inicio")
    data_fim = payload.get("data_fim")
    total_ocorrencias_consulta = _safe_int(payload.get("total_ocorrencias_consulta"), -1)
    ocorrencias_selecionadas = payload.get("ocorrencias_selecionadas")
    if ocorrencias_selecionadas is None:
        ocorrencias_selecionadas = []
    elif not isinstance(ocorrencias_selecionadas, list):
        return _erro("Formato inválido para ocorrências selecionadas.")

    if not cpf or not vinculo_id or not data_inicio or not data_fim:
        return _erro("Dados obrigatórios não informados.")

    selected_map = {}
    for item in ocorrencias_selecionadas:
        try:
            oid = int(item.get("id"))
        except (TypeError, ValueError, AttributeError):
            continue
        if oid <= 0:
            continue
        selected_map[oid] = item.get("tipo_de_ocorrencia_grupo")

    mensagem_ocorrencias = None
    if not selected_map:
        ocorrencias_por_grupo = {key: [] for key in GRUPOS_ORDEM}
        if total_ocorrencias_consulta >= 0:
            if total_ocorrencias_consulta == 0:
                mensagem_ocorrencias = "Vínculo não possui nenhuma ocorrência"
            else:
                mensagem_ocorrencias = "Nenhuma ocorrência selecionada para o período."
        else:
            ocorrencias_resp = buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim)
            ocorrencias_data = _response_json(ocorrencias_resp)

            if ocorrencias_resp.status_code >= 400 or ocorrencias_data.get("status") != "success":
                msg = ocorrencias_data.get("message") or "Erro ao buscar ocorrências para o relatório."
                return _erro(msg)

            ocorrencias_api = ocorrencias_data.get("data") or []
            if ocorrencias_api:
                mensagem_ocorrencias = "Nenhuma ocorrência selecionada para o período."
            else:
                mensagem_ocorrencias = "Vínculo não possui nenhuma ocorrência"
    else:
        ocorrencias_resp = buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim)
        ocorrencias_data = _response_json(ocorrencias_resp)

        if ocorrencias_resp.status_code >= 400 or ocorrencias_data.get("status") != "success":
            msg = ocorrencias_data.get("message") or "Erro ao buscar ocorrências para o relatório."
            return _erro(msg)

        ocorrencias_api = ocorrencias_data.get("data") or []
        ocorrencias_filtradas = [o for o in ocorrencias_api if _safe_int(o.get("id", -1)) in selected_map]

        if not ocorrencias_filtradas:
            return _erro("As ocorrências selecionadas não foram encontradas na consulta atual.")

        ocorrencias_por_grupo = {key: [] for key in GRUPOS_ORDEM}
        for ocorrencia in ocorrencias_filtradas:
            oid = _safe_int(ocorrencia.get("id"))
            grupo = selected_map.get(oid) or ocorrencia.get("tipo_de_ocorrencia_grupo") or "cessao"
            if grupo in ("outro", "outros"):
                grupo = "cessao"
            if grupo not in ocorrencias_por_grupo:
                grupo = "cessao"
            ocorrencias_por_grupo[grupo].append(ocorrencia)

    vinculos_resp = buscar_dados_do_servidor_api(cpf)
    vinculos_data = _response_json(vinculos_resp)
    if vinculos_resp.status_code >= 400 or vinculos_data.get("status") != "success":
        msg = vinculos_data.get("message") or "Erro ao buscar dados do servidor para o relatório."
        return _erro(msg)

    try:
        cabecalho = _montar_cabecalho_servidor(vinculo_id=vinculo_id, dados_servidor=vinculos_data)
    except ValueError as exc:
        return _erro(str(exc))

    periodo = f"{_format_date_br(data_inicio)} a {_format_date_br(data_fim)}"
    pdf_bytes = build_relatorio_ocorrencias_pdf(
        cabecalho,
        periodo,
        ocorrencias_por_grupo,
        mensagem_ocorrencias=mensagem_ocorrencias,
    )

    file_name = f"relatorio_ocorrencias_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    return ResultadoGeracaoPdf(ok=True, pdf_bytes=pdf_bytes, filename=file_name)
