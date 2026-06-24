# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

import pandas as pd
import json
import os
# Imports de Terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session
from pathlib import Path

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_financas.sistema_de_financas import gerar_dare_financeiro, buscar_registros

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_financas_blueprint = Blueprint('sistema_de_financas', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_financas_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def menu():
    try:
        # Busca o nível de acesso do usuário para esse sistema
        nivel_acesso = get_nivel_acesso_usuario("Sistema de Finanças")

        # Renderiza a página
        return render_template("sistema_de_financas/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)
    
    except Exception as e:
        return render_template("base/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)
    


@sistema_de_financas_blueprint.route("/gerar_dare_reassarcimento",methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_ressarcimento_page():
    
    status_lista=[
        "Pendente",
        "Enviado",
        "Todos"
    ]

    if request.method == "POST":

        data_liq= request.form.get("data_vencimento_liquido")
        data_dares= request.form.get("data_vencimento_dares")
        query= request.form.get("filtro-busca")
        status= request.form.get("filtro-status")
        competencia= request.form.get("filtro-mes")    
        diretorio = request.files.get("caminho_planilha_ressarcimento")

        if not diretorio or diretorio.filename == "":
            flash("Selecione um arquivo para importar.", "warning")
            return render_template("sistema_de_financas/gerar_dare/gerar_dare_ressarcimento.html",registros=[], data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, status_lista=status_lista)

        diretorio = request.files.get("caminho_planilha_ressarcimento")

        caminho_planilha = Path(r"Z:\SPF\GOF\Dares Folha\ControleEmissãoDARE.xlsx")

        diretorio.save(caminho_planilha)


        registros = buscar_registros(caminho_planilha, "", "Pendente", "")
        session["caminho_planilha_ressarcimento"]= diretorio.filename
        return render_template("sistema_de_financas/gerar_dare/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, nome_arq=diretorio.filename, status_lista=status_lista)

    data_liq= request.args.get("data_vencimento_liquido")
    data_dares= request.args.get("data_vencimento_dares")
    query= request.args.get("filtro-busca")
    status= request.args.get("filtro-status", "Pendente") 
    competencia= request.args.get("filtro-mes")

    registros = buscar_registros(r"Z:\SPF\GOF\Dares Folha\ControleEmissãoDARE.xlsx", query, status, competencia)

    return render_template("sistema_de_financas/gerar_dare/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, status_lista=status_lista)
     

@sistema_de_financas_blueprint.route("/gerar_dare_ress_automacao",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_ress_automacao():

    print("ENTROU NA ROTA DA AUTOMAÇÃO")
    print("FORM RECEBIDO:", request.form)

    ids_filtrados = request.form.getlist("buscar-ids")
    print("IDS FILTRADOS:", ids_filtrados)

    caminho_planilha = Path(r"Z:\SPF\GOF\Dares Folha\ControleEmissãoDARE.xlsx")

    data_vencimento_liquido = request.form.get("data_vencimento_liquido")
    data_vencimento_dares = request.form.get("data_vencimento_dares")

    """
        Bucas os ID (linhas) dos itens filtrados,
        depois cria um lista de processos onde
        pega apenas as informações das linhas filtradas
    """

    ids_filtrados= request.form.getlist("buscar-ids")
    if not ids_filtrados:
        flash("Nenhum processo foi selecionado para gerar dare","warning")
        return redirect(url_for("sistema_de_financas.gerar_dare_ressarcimento_page"))

    ids_filtrados= [int(id) for id in ids_filtrados]

    df= pd.read_excel(caminho_planilha, "BASE")
    df.columns= df.columns.str.strip()

    # Lista de processos
    processos=[]

    for linha_excel in ids_filtrados:
        # -2 pra pegar a linha correta no data frame 
        row= df.iloc[linha_excel - 2]
        servidor=row.to_dict()
        servidor["id"]= linha_excel
        processos.append(servidor)

    resultado = gerar_dare_financeiro(data_vencimento_dares, data_vencimento_liquido, processos)

    flash(resultado["message"], resultado["status"])

    return redirect(url_for("sistema_de_financas.gerar_dare_ressarcimento_page"))