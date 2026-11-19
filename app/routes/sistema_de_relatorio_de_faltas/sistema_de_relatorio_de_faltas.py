# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import tempfile

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session, send_file
from werkzeug.utils import secure_filename

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_relatorio_de_faltas.sistema_de_relatorio_de_faltas import (
    atualiza_tabela_service,
    obter_dados_dashboard_faltas_service
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_relatorio_de_faltas_blueprint = Blueprint("sistema_de_relatorio_de_faltas", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_relatorio_de_faltas_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def dashboard_faltas():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")

    if nivel_acesso < 2:
        dados_bi = obter_dados_dashboard_faltas_service(coordencao_id=session['modulacao']['unidade']['coordenacao_regional']['id'])
    else:
        dados_bi = obter_dados_dashboard_faltas_service()
    
    return render_template("sistema_de_relatorio_de_faltas/dashboard/dashboard_faltas.html", dados=dados_bi, nivel_acesso=nivel_acesso)

@sistema_de_relatorio_de_faltas_blueprint.route("/atualizar_faltas", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Relatório de Faltas", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def atualizar_faltas():

    if request.method == "GET":
        return redirect(url_for(".dashboard_faltas"))

    arquivo = request.files.get("arquivo_faltas")

    if not arquivo or arquivo.filename == "":
      flash("Nenhum arquivo foi selecionado para atualização.", "warning")
      return redirect(url_for(".dashboard_faltas"))

    nome_seguro = secure_filename(arquivo.filename)
    if not nome_seguro.lower().endswith(".xls"):
      flash(
          "Formato inválido. Envie o relatório no formato .xls exportado pelo"
          " SFR.",
          "danger",
      )
      return redirect(url_for(".dashboard_faltas"))

    caminho_temporario = None
    try:
        # Salva em arquivo temporário para o pandas/xlrd ler com segurança
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xls") as temp_file:
          arquivo.save(temp_file.name)
          caminho_temporario = temp_file.name

        resultado = atualiza_tabela_service(caminho_temporario)

        flash(
            f"Planilha atualizada com sucesso (Ref: {resultado['mes_referencia']})! "
            f"Inseridos: {resultado['registros_inseridos']} | "
            f"Atualizados: {resultado['registros_atualizados']} | "
            f"Abonados/Removidos: {resultado['registros_removidos_abono']}.",
            "success",
        )
    
    except Exception as e:
        flash(f"Falha ao atualizar a planilha de faltas: {str(e)}", "danger")

    finally:
        if caminho_temporario and os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

    return redirect(url_for(".dashboard_faltas"))