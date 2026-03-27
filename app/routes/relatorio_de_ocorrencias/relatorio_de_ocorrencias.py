# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import json
from datetime import date, datetime
from io import BytesIO

from flask import Blueprint, jsonify, request, render_template, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.relatorio_de_ocorrencias.relatorio_de_ocorrencias import (
    buscar_dados_do_servidor_api,
    buscar_ocorrencias_api
)
from app.services.relatorio_de_ocorrencias.pdf_builder import build_relatorio_ocorrencias_pdf
from app.routes.relatorio_de_ocorrencias.mocks.preview_pdf_local import PREVIEW_PDF_LOCAL_DATA_BY_SIZE

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

relatorio_de_ocorrencias_blueprint = Blueprint("relatorio_de_ocorrencias", __name__)

GRUPOS_ORDEM = ["com_remuneracao", "sem_remuneracao", "outro"]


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


def _diff_ymd(start, end):
    years = end.year - start.year
    months = end.month - start.month
    days = end.day - start.day

    if days < 0:
        months -= 1
        if end.month == 1:
            prev_month = 12
            prev_year = end.year - 1
        else:
            prev_month = end.month - 1
            prev_year = end.year
        days_in_prev_month = (date(end.year, end.month, 1) - date(prev_year, prev_month, 1)).days
        days += days_in_prev_month

    if months < 0:
        years -= 1
        months += 12
    return years, months, days


def _format_elapsed(start_date):
    if not start_date:
        return "-"
    y, m, d = _diff_ymd(start_date, date.today())
    return f"{y} anos, {m} meses, {d} dias"


def _get_payload():
    if request.is_json:
        return request.get_json(silent=True) or {}

    payload_json = request.form.get("payload_json")
    if payload_json:
        try:
            return json.loads(payload_json)
        except json.JSONDecodeError:
            return {}
    return {}


def _montar_cabecalho_servidor(cpf, vinculo_id, vinculos_cache=None):
    vinculos_data = vinculos_cache or {}
    vinculos = vinculos_data.get("vinculos") or []
    vinculo_match = next((v for v in vinculos if str(v.get("id")) == str(vinculo_id)), {})

    detalhado_resp = buscar_dados_do_servidor_api(vinculo_id)
    detalhado_data = _response_json(detalhado_resp) if detalhado_resp is not None else {}

    servidor_resp = buscar_dados_do_servidor_api(cpf)
    servidor_data = _response_json(servidor_resp) if servidor_resp is not None else {}
    servidor_obj = (servidor_data.get("data") or {}).get("servidor") or {}
    if not isinstance(servidor_obj, dict):
        servidor_obj = {}

    nome_servidor = (
        vinculos_data.get("nome_servidor_local")
        or detalhado_data.get("nome_servidor")
        or servidor_obj.get("nome")
        or "-"
    )

    cargo = (
        detalhado_data.get("cargo")
        or ((vinculo_match.get("cargo") or {}).get("descricao"))
        or "-"
    )

    data_inicio = (
        detalhado_data.get("data_inicio_vinculo")
        or vinculo_match.get("data_inicio")
        or "-"
    )

    idade = detalhado_data.get("idade") or "-"
    tempo_servico = detalhado_data.get("tempo_servico") or "-"

    sexo_raw = servidor_obj.get("sexo")
    if sexo_raw == "M":
        sexo = "Masculino"
    elif sexo_raw == "F":
        sexo = "Feminino"
    elif sexo_raw:
        sexo = str(sexo_raw)
    else:
        sexo = "-"

    # Fallback de idade caso venha somente data de nascimento no endpoint de servidor.
    if idade == "-":
        data_nascimento = servidor_obj.get("data_nascimento")
        nascimento = _parse_date_flex(data_nascimento)
        if nascimento:
            idade = _format_elapsed(nascimento)

    # Fallback de tempo de servico com base no inicio do vinculo.
    if tempo_servico == "-":
        inicio = _parse_date_flex(data_inicio)
        tempo_servico = _format_elapsed(inicio) if inicio else "-"

    numero_vinculo = (
        detalhado_data.get("numero_vinculo")
        or vinculo_match.get("vinculo")
        or "-"
    )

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
    }

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@relatorio_de_ocorrencias_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de acessos.

    - / (GET) - Rota para a página inicial do sistema de acessos.

    Returns:
        render_template: Template HTML da página inicial do sistema de acessos.
    """
    return render_template("relatorio_de_ocorrencias/home/home.html")


@relatorio_de_ocorrencias_blueprint.route("/buscar_dados_do_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def buscar_dados_do_servidor():
    """
    Proxy do Portal-SGDP para a API sgdp.

    Endpoint:
        POST /relatorio_de_ocorrencias/buscar_dados_do_servidor

    Request JSON:
        {
            "cpf": "769.942.011-04"
        }

    Response JSON (200 - sucesso):
        {
            "status": "success",
            "dados_do_servidor": {
                "cpf": "769.942.011-04",
                "idade": 52,
                "nome": "HUDSON AMARAU DE OLIVEIRA",
                "sexo": "M"
            },
            "vinculos": [
                {
                    "vinculo_id": 26236,
                    "vinculo_num": 244537,
                    "data_inicio": "2004-02-20",
                    "data_fim": null,
                    "lotacao": "SUPERINTENDÊNCIA DE GESTÃO E DESENVOLVIMENTO DE PESSOAS",
                    "cre": "CENTRALIZADA",
                    "nome_cargo": "Professor - IV",
                    "tempo_de_servico": "22 anos e 1 meses"
                }
            ]
        }

    Response JSON (200 - servidor não encontrado):
        {
            "status": "success",
            "dados_do_servidor": [],
            "vinculos": []
        }

    Response JSON (400 - validação no Portal):
        {
            "status": "error",
            "message": "CPF não informado."
        }

    Response em caso de erro da API SGDP:
        O Portal apenas propaga o corpo retornado por SGDP e o mesmo
        status code da resposta upstream.

    """

    payload = request.get_json() or {}
    cpf = payload.get("cpf")

    if not cpf:
        return jsonify({"status": "error", "message": "CPF não informado."}), 400
    
    response = buscar_dados_do_servidor_api(cpf)
    return jsonify(response.json()), response.status_code


@relatorio_de_ocorrencias_blueprint.route("/buscar_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def buscar_ocorrencias():
    payload = request.get_json(silent=True) or {}
    vinculo_id = payload.get("vinculo_id")
    data_inicio = payload.get("data_inicio")
    data_fim = payload.get("data_fim")

    if not vinculo_id or not data_inicio or not data_fim:
        return jsonify(
            {
                "status": "error",
                "message": "Informe vinculo_id, data_inicio e data_fim.",
            }
        ), 400

    response = buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim)
    return jsonify(response.json()), response.status_code


@relatorio_de_ocorrencias_blueprint.route("/gerar_pdf_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def gerar_pdf_ocorrencias():
    payload = _get_payload()
    cpf = (payload.get("cpf") or "").strip()
    vinculo_id = payload.get("vinculo_id")
    data_inicio = payload.get("data_inicio")
    data_fim = payload.get("data_fim")
    ocorrencias_selecionadas = payload.get("ocorrencias_selecionadas") or []

    if not cpf or not vinculo_id or not data_inicio or not data_fim:
        return jsonify({"status": "error", "message": "Dados obrigatórios não informados."}), 400

    if not isinstance(ocorrencias_selecionadas, list) or not ocorrencias_selecionadas:
        return jsonify({"status": "error", "message": "Selecione ao menos uma ocorrência."}), 400

    selected_map = {}
    for item in ocorrencias_selecionadas:
        try:
            oid = int(item.get("id"))
        except (TypeError, ValueError, AttributeError):
            continue
        if oid <= 0:
            continue
        selected_map[oid] = item.get("tipo_de_ocorrencia_grupo")

    if not selected_map:
        return jsonify({"status": "error", "message": "Nenhuma ocorrência válida selecionada."}), 400

    ocorrencias_resp = buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim)
    ocorrencias_data = _response_json(ocorrencias_resp)

    if ocorrencias_resp.status_code >= 400 or ocorrencias_data.get("status") != "success":
        msg = ocorrencias_data.get("message") or "Erro ao buscar ocorrências para o relatório."
        return jsonify({"status": "error", "message": msg}), 400

    ocorrencias_api = ocorrencias_data.get("data") or []
    ocorrencias_filtradas = [o for o in ocorrencias_api if _safe_int(o.get("id", -1)) in selected_map]

    if not ocorrencias_filtradas:
        return jsonify({"status": "error", "message": "As ocorrências selecionadas não foram encontradas na consulta atual."}), 400

    ocorrencias_por_grupo = {key: [] for key in GRUPOS_ORDEM}
    for ocorrencia in ocorrencias_filtradas:
        oid = _safe_int(ocorrencia.get("id"))
        grupo = selected_map.get(oid) or ocorrencia.get("tipo_de_ocorrencia_grupo") or "outro"
        if grupo not in ocorrencias_por_grupo:
            grupo = "outro"
        ocorrencias_por_grupo[grupo].append(ocorrencia)

    vinculos_resp = buscar_dados_do_servidor_api(cpf)
    vinculos_data = _response_json(vinculos_resp)
    cabecalho = _montar_cabecalho_servidor(cpf, vinculo_id, vinculos_cache=vinculos_data)

    periodo = f"{_format_date_br(data_inicio)} a {_format_date_br(data_fim)}"
    pdf_bytes = build_relatorio_ocorrencias_pdf(cabecalho, periodo, ocorrencias_por_grupo)

    file_name = f"relatorio_ocorrencias_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name=file_name,
    )
    response.headers["Content-Disposition"] = f'inline; filename="{file_name}"'
    return response

@relatorio_de_ocorrencias_blueprint.route("/preview_pdf_local", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def preview_pdf_local():
    tamanho = (request.args.get("t") or "m").strip().lower()
    preview_data = PREVIEW_PDF_LOCAL_DATA_BY_SIZE.get(tamanho, PREVIEW_PDF_LOCAL_DATA_BY_SIZE["m"])

    cabecalho = preview_data["cabecalho"]
    periodo = preview_data["periodo"]
    ocorrencias_por_grupo = preview_data["ocorrencias_por_grupo"]

    pdf_bytes = build_relatorio_ocorrencias_pdf(cabecalho, periodo, ocorrencias_por_grupo)
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="preview_relatorio_ocorrencias.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="preview_relatorio_ocorrencias.pdf"'
    return response
