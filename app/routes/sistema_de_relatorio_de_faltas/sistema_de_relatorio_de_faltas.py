# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import tempfile

# Imports de terceiros
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from flask import Blueprint, flash, redirect, request, url_for, render_template, jsonify, session, send_file
from werkzeug.utils import secure_filename

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.services.sistema_de_relatorio_de_faltas.sistema_de_relatorio_de_faltas import (
    atualizar_tabela_service,
    obter_dados_dashboard_faltas_service,
    obter_unidades_hierarquia_service,
    gerar_excel_dashboard_faltas_service,
    atualizar_data_limite_service
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_relatorio_de_faltas_blueprint = Blueprint("sistema_de_relatorio_de_faltas", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

def _obter_unidades_e_coordenacoes_ativas_sessao(hoje: date) -> tuple[list[int], list[int]]:
    
    modulacoes = session.get("modulacoes_ativas") or []
    if isinstance(modulacoes, dict):
        modulacoes = [modulacoes]

    unidades_ids = set()
    coordenacoes_ids = set()

    for mod in modulacoes:
        unidade = mod.get("unidade") or {}
        u_id = unidade.get("id") or mod.get("unidade_id")
        c_id = unidade.get("coordenacao_regional_id")
        if u_id is not None:
            unidades_ids.add(int(u_id))
        if c_id is not None:
            coordenacoes_ids.add(int(c_id))

    # Fallback para unidade do vínculo ativo caso não haja modulação ativa
    if not unidades_ids:
        vinculos = session.get("vinculos") or session.get("vinculo") or []
        if isinstance(vinculos, dict):
            vinculos = [vinculos]
        for vinc in vinculos:
            u_id = vinc.get("unidade_id") or (vinc.get("unidade") or {}).get("id")
            c_id = (vinc.get("unidade") or {}).get("coordenacao_regional_id")
            if u_id is not None:
                unidades_ids.add(int(u_id))
            if c_id is not None:
                coordenacoes_ids.add(int(c_id))

    return list(unidades_ids), list(coordenacoes_ids)

def _resolver_escopo_acesso_usuario(nivel_acesso: int) -> tuple[list[int] | None, list[int] | None]:
    """
    Retorna (coordenacoes_ids, unidades_ids) conforme a hierarquia:
    - Nível 1: apenas própria unidade
    - Nível 2: unidades da gerência (própria unidade + filhas diretas via mdl/unidade_superior)
    - Nível 3: unidades da superintendência (própria unidade + gerências + unidades subordinadas)
    - Nível 4: todas as unidades da coordenação regional
    - Nível 5 e 6: acesso irrestrito (None, None)
    """
    if nivel_acesso >= 5:
        return None, None

    hoje = date.today()
    unidades_base_ids, coordenacoes_base_ids = _obter_unidades_e_coordenacoes_ativas_sessao(hoje)

    if nivel_acesso == 4:
        return coordenacoes_base_ids, None

    if nivel_acesso == 3:
        unidades_sup = obter_unidades_hierarquia_service(
            unidades_base_ids=unidades_base_ids,
            profundidade_maxima=2,
        )
        return None, unidades_sup

    if nivel_acesso == 2:
        unidades_ger = obter_unidades_hierarquia_service(
            unidades_base_ids=unidades_base_ids,
            profundidade_maxima=1,
        )
        return None, unidades_ger

    # Nível 1: apenas a própria unidade
    return None, unidades_base_ids

@sistema_de_relatorio_de_faltas_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def dashboard_faltas():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")
    coordenacoes_ids, unidades_ids = _resolver_escopo_acesso_usuario(nivel_acesso)

    dados_bi = obter_dados_dashboard_faltas_service(
        coordenacoes_ids=coordenacoes_ids,
        unidades_ids=unidades_ids,
    )

    return render_template(
        "sistema_de_relatorio_de_faltas/dashboard/dashboard_faltas.html",
        dados=dados_bi,
        nivel_acesso=nivel_acesso,
    )

@sistema_de_relatorio_de_faltas_blueprint.route("/atualizar_faltas", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Analista 2", verifica_pasta_z=False)
def atualizar_faltas():
    if request.method == "GET":
        return redirect(url_for(".dashboard_faltas"))

    arquivo = request.files.get("arquivo_faltas")

    if not arquivo or arquivo.filename == "":
        return jsonify({
            "status": "erro",
            "mensagem": "Nenhum arquivo foi selecionado para atualização.",
        }), 400

    nome_seguro = secure_filename(arquivo.filename)
    if not nome_seguro.lower().endswith(".xls"):
        return jsonify({
            "status": "erro",
            "mensagem": "Formato inválido. Envie o relatório no formato .xls exportado pelo SFR.",
        }), 400

    caminho_temporario = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xls") as temp_file:
            arquivo.save(temp_file.name)
            caminho_temporario = temp_file.name

        resultado = atualizar_tabela_service(caminho_temporario)

        if resultado.get("status") != "sucesso":
            return jsonify({
                "status": "erro",
                "mensagem": resultado.get("mensagem") or "Falha ao atualizar a planilha de faltas.",
            }), 400

        flash(
            f"Planilha atualizada com sucesso (Ref: {resultado['mes_referencia']})! "
            f"Inseridos: {resultado['registros_inseridos']} | "
            f"Atualizados: {resultado['registros_atualizados']} | "
            f"Abonados/Removidos: {resultado['registros_removidos_abono']}.",
            "success",
        )

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({
            "status": "erro",
            "mensagem": f"Falha ao atualizar a planilha: {str(e)}",
        }), 500

    finally:
        if caminho_temporario and os.path.exists(caminho_temporario):
            try:
                os.remove(caminho_temporario)
            except OSError:
                pass

@sistema_de_relatorio_de_faltas_blueprint.route("/exportar_excel", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def exportar_excel_faltas():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")
    coordenacoes_restritas_ids, unidades_restritas_ids = _resolver_escopo_acesso_usuario(nivel_acesso)

    filtros_ui = request.get_json(silent=True) or {}

    try:
        arquivo_excel, nome_arquivo = gerar_excel_dashboard_faltas_service(
            coordenacoes_restritas_ids=coordenacoes_restritas_ids,
            unidades_restritas_ids=unidades_restritas_ids,
            filtros_ui=filtros_ui,
        )

        return send_file(
            arquivo_excel,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=nome_arquivo,
        )
    except Exception as e:
        return jsonify({
            "status": "erro",
            "mensagem": f"Falha ao gerar arquivo Excel: {str(e)}",
        }), 500

@sistema_de_relatorio_de_faltas_blueprint.route("/atualizar_data_limite", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Analista 2", verifica_pasta_z=False)
def atualizar_data_limite():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")
    if nivel_acesso < 6:
        return jsonify({
            "status": "erro",
            "mensagem": "Acesso negado. Apenas usuários de nível 6 ou superior podem alterar a data limite.",
        }), 403

    dados = request.get_json(silent=True) or {}
    data_limite = str(dados.get("data_limite") or "").strip()

    if not data_limite or len(data_limite) != 10:
        return jsonify({
            "status": "erro",
            "mensagem": "Informe a data no formato 00/00/0000.",
        }), 400

    try:
        datetime.strptime(data_limite, "%d/%m/%Y")
    except ValueError:
        return jsonify({
            "status": "erro",
            "mensagem": "Data inválida. Verifique o dia, mês e ano informados.",
        }), 400

    resultado = atualizar_data_limite_service(data_limite)
    if resultado.get("status") != "sucesso":
        return jsonify({
            "status": "erro",
            "mensagem": resultado.get("mensagem") or "Não foi possível salvar a data limite.",
        }), 400

    return jsonify(resultado), 200