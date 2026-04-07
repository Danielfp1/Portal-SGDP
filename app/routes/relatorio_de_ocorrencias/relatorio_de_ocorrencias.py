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
from app.routes.relatorio_de_ocorrencias.mocks.preview_pdf_local import mock_pdf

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

    tempo_servico = vinculo_match.get("tempo_de_servico")
    if not tempo_servico:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.tempo_de_servico' ausente.")
    
    lotacao = vinculo_match.get("lotacao")
    if not lotacao:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.lotacao' ausente.")
    
    funcao = vinculo_match.get("funcao")
    if not funcao:
        raise ValueError("Resposta inválida da API de servidor: campo 'vinculos.funcao' ausente.")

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
                    "funcao": "SUPERINTENDENTE",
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
    if vinculos_resp.status_code >= 400 or vinculos_data.get("status") != "success":
        msg = vinculos_data.get("message") or "Erro ao buscar dados do servidor para o relatório."
        return jsonify({"status": "error", "message": msg}), 400

    try:
        cabecalho = _montar_cabecalho_servidor(vinculo_id=vinculo_id, dados_servidor=vinculos_data)
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400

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
    preview_data = mock_pdf.get(tamanho, mock_pdf["m"])

    cabecalho = preview_data["cabecalho"]
    periodo = preview_data["periodo"]
    ocorrencias_por_grupo = {
        key: list((preview_data["ocorrencias_por_grupo"] or {}).get(key) or [])
        for key in GRUPOS_ORDEM
    }

    pdf_bytes = build_relatorio_ocorrencias_pdf(cabecalho, periodo, ocorrencias_por_grupo)
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="preview_relatorio_ocorrencias.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="preview_relatorio_ocorrencias.pdf"'
    return response
