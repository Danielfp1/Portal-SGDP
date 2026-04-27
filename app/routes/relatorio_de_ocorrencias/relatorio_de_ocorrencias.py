# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import json
from io import BytesIO

from flask import Blueprint, Response, jsonify, request, render_template, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.relatorio_de_ocorrencias.gerar_relatorio_ocorrencias_pdf_service import (
    gerar_pdf_ocorrencias as gerar_pdf_ocorrencias_service,
)
from app.services.relatorio_de_ocorrencias.relatorio_de_ocorrencias import (
    buscar_dados_do_servidor_api,
    buscar_ocorrencias_api
)
from app.services.relatorio_de_ocorrencias.pdf_builder import GRUPOS_ORDEM, build_relatorio_ocorrencias_pdf
from app.routes.relatorio_de_ocorrencias.mocks.preview_pdf_local import mock_pdf

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

relatorio_de_ocorrencias_blueprint = Blueprint("relatorio_de_ocorrencias", __name__)


def _aplicar_headers_seguranca_pdf(response: Response) -> Response:
    """Evita cache agressivo do PDF e reduz vazamento do URL em Referer."""
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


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


################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@relatorio_de_ocorrencias_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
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
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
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
                    "tipo_grupo_cargo": "Cargo Efetivo",
                    "data_inicio_funcao": "2018-03-01",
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
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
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
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
def gerar_pdf_ocorrencias():
    resultado = gerar_pdf_ocorrencias_service(_get_payload())
    if not resultado.ok:
        return jsonify(resultado.erro_body), resultado.status_code
    response = send_file(
        BytesIO(resultado.pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name=resultado.filename,
    )
    response.headers["Content-Disposition"] = f'inline; filename="{resultado.filename}"'
    return _aplicar_headers_seguranca_pdf(response)


def _preview_pdf_local_bytes(tamanho: str) -> bytes:
    """Gera bytes do PDF de pré-visualização local (mock). ``tamanho``: p, m ou g."""
    tamanho = (tamanho or "m").strip().lower()
    preview_data = mock_pdf.get(tamanho, mock_pdf["m"])
    cabecalho = preview_data["cabecalho"]
    periodo = preview_data["periodo"]
    ocorrencias_por_grupo = {
        key: list((preview_data["ocorrencias_por_grupo"] or {}).get(key) or [])
        for key in GRUPOS_ORDEM
    }
    return build_relatorio_ocorrencias_pdf(cabecalho, periodo, ocorrencias_por_grupo)


@relatorio_de_ocorrencias_blueprint.route("/preview_pdf_local/arquivo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
def preview_pdf_local_arquivo():
    """Devolve o PDF de teste (mock) para uso com ``fetch`` na página de pré-visualização."""
    tamanho = (request.args.get("t") or "m").strip().lower()
    pdf_bytes = _preview_pdf_local_bytes(tamanho)
    response = send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=False,
        download_name="preview_relatorio_ocorrencias.pdf",
    )
    response.headers["Content-Disposition"] = 'inline; filename="preview_relatorio_ocorrencias.pdf"'
    return _aplicar_headers_seguranca_pdf(response)


@relatorio_de_ocorrencias_blueprint.route("/preview_pdf_local", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatórios de Ocorrências", descricao_nivel_minimo="Usuário")
def preview_pdf_local():
    """Página HTML que abre o PDF de teste no modal (parâmetro ``t``: p, m ou g)."""
    tamanho = (request.args.get("t") or "m").strip().lower()
    return render_template(
        "relatorio_de_ocorrencias/preview_pdf_local.html",
        t=tamanho,
    )
