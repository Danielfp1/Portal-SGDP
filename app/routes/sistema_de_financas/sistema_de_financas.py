# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

import pandas as pd
import json
import os
# Imports de Terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session, send_file, abort, current_app
from pathlib import Path
from itsdangerous import URLSafeTimedSerializer, BadSignature
from secrets import token_urlsafe
from uuid import uuid4
import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_financas.sistema_de_financas import gerar_dare_financeiro, buscar_registros, liquidar_folha_service, liquidar_empenhos_service, gerar_dare_service, gerar_rascunho_folha_service, verificar_cmdf_service, importar_empenhos_service, consultar_empenhos_service, migrar_empenhos_service
from app.scripts.gerof.verificar_cmdf import gerar_excel_cmdf
################################################################################################################################################################################################
# Globais
################################################################################################################################################################################################

# Rota
sistema_de_financas_blueprint = Blueprint('sistema_de_financas', __name__)

# Caminhos planilhas
CAMINHO_PLANILHA_DARE_RESSARCIMENTO= Path(r"Z:\SPF\GOF\Dares Folha\ControleEmissãoDARE.xlsx")
CAMINHO_PLALINHA_DARE= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Dares\Dares\ControleDareGeral.xlsx")
CAMINHO_PLANILHA_LIQUIDAR_FOLHA= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar Folha\ControleLiquidarFolha.xlsx")
CAMINHO_PLANILHA_LIQUIDAR= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar\ControleLiquidar.xlsx") 
CAMINHO_PLANILHA_RASCUNHAR_FOLHA= Path(r"Z:\SPF\GOF\Automações Gerof\ControleRascunhoFolha\PlanilhaControleRascunhoFolha.xlsx")
# Caminhos Planilha Modelos
CAMINHO_PLANILHA_MODELO_LIQUIDAR= Path(r"Z:\SPF\GOF\Automações Gerof\Planilhas Modelo\ControleLiquidarGeral.xlsx")
################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

##################################
# Rotas Gerar Dare Ressarcimento
##################################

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
            return render_template("sistema_de_financas/gerar_dare_ressarcimento/gerar_dare_ressarcimento.html",registros=[], data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, status_lista=status_lista)

        diretorio = request.files.get("caminho_planilha_ressarcimento")

        caminho_planilha = CAMINHO_PLANILHA_DARE_RESSARCIMENTO

        diretorio.save(caminho_planilha)


        registros = buscar_registros(caminho_planilha, "", "Pendente", "", "BASE")
        session["caminho_planilha_ressarcimento"]= diretorio.filename
        return render_template("sistema_de_financas/gerar_dare_ressarcimento/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, nome_arq=diretorio.filename, status_lista=status_lista)

    data_liq= request.args.get("data_vencimento_liquido")
    data_dares= request.args.get("data_vencimento_dares")
    query= request.args.get("filtro-busca")
    status= request.args.get("filtro-status", "Pendente") 
    competencia= request.args.get("filtro-mes")

    registros = buscar_registros(CAMINHO_PLANILHA_DARE_RESSARCIMENTO, query, status, competencia, "BASE")

    return render_template("sistema_de_financas/gerar_dare_ressarcimento/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, status_lista=status_lista)
     

@sistema_de_financas_blueprint.route("/gerar_dare_ress_automacao",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_ress_automacao():

    ids_filtrados = request.form.getlist("buscar-ids")
    print("IDS FILTRADOS:", ids_filtrados)

    caminho_planilha = CAMINHO_PLANILHA_DARE_RESSARCIMENTO

    data_vencimento_liquido = request.form.get("data_vencimento_liquido")
    data_vencimento_dares = request.form.get("data_vencimento_dares")

    if not data_vencimento_liquido or not data_vencimento_dares:
        flash("Preencher os campos de datas antes de gerar os dares!!!", "warning")
        return redirect(url_for("sistema_de_financas.gerar_dare_ressarcimento_page"))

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


###################
# Rotas LIQUIDAR FOLHA
###################

@sistema_de_financas_blueprint.route("/liquidar_folha", methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def liquidar_folha_page():
    
    empenhos= []

    if request.method == "POST":
        arquivo= request.files.get("caminho_planilha_liquidar_folha")

        if not arquivo or arquivo.filename == "":
            flash("Selecione um arquivo para importar!!!", "warning")
            return render_template("sistema_de_financas/liquidar_folha/liquidar_folha.html", empenhos=empenhos)

        arquivo.save(str(CAMINHO_PLANILHA_LIQUIDAR_FOLHA))
        
        df = pd.read_excel(CAMINHO_PLANILHA_LIQUIDAR_FOLHA, "BaseLiq")
        df.columns = df.columns.str.strip()
        df= df[df["Situação"].fillna("").str.lower() != "ok"]
        empenhos = df.to_dict(orient="records")

    return render_template("sistema_de_financas/liquidar_folha/liquidar_folha.html", empenhos=empenhos)


@sistema_de_financas_blueprint.route("/liquidar_folha_automacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def liquidar_folha_automacao():
    
    df= pd.read_excel(CAMINHO_PLANILHA_LIQUIDAR_FOLHA, "BaseLiq")
    df.columns= df.columns.str.strip()
    df= df[df["Situação"].fillna("").str.lower() != "ok"]
    
    empenhos= df.to_dict("records")
    
    liquidar_folha_service(empenhos)
    flash("Liquidação concluída", "success")

    return redirect(url_for("sistema_de_financas.liquidar_folha_page"))

#######################
# Rotas LIQUIDAR GERAL
#######################

@sistema_de_financas_blueprint.route("/liquidar", methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def liquidar_page():

    empenhos= []
    
    if request.method == "POST":
        arquivo= request.files.get("caminho_planilha_liquidar")
        
        if not arquivo or arquivo.filename == "":
            flash("Selecione um arquivo para importar!!!", "warning")
            return render_template("sistema_de_financas/liquidar/liquidar.html", empenhos=empenhos)

        # Substitui a planilha "Escondida" pela que acabou de ser importada pelo usuario
        arquivo.save(str(CAMINHO_PLANILHA_LIQUIDAR))
        
        df= pd.read_excel(CAMINHO_PLANILHA_LIQUIDAR, "BASE")
        df.columns= df.columns.str.strip()
        df= df[df["Situação"].fillna("").str.lower() != "ok"]
        empenhos= df.to_dict(orient="records")

    return render_template("sistema_de_financas/liquidar/liquidar.html", empenhos=empenhos)


@sistema_de_financas_blueprint.route("/liquidar_automacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def liquidar_automacao():

    # Chama a planilha "Escondida" para gerar a automação
    df= pd.read_excel(CAMINHO_PLANILHA_LIQUIDAR, "BASE")
    df.columns= df.columns.str.strip()
    df= df[df["Situação"].fillna("").str.lower() != "ok"]
    print("\n===== PLANILHA COMPLETA ======")
    print(df)
    print(f"Quantidade antes do filtros: {len(df)}")

    empenhos= df.to_dict("records")

    print("\n===== EMPENHOS ENVIADOS AO SERVICE ======")
    for i, empenho in enumerate(empenhos, start=1):
        print(
            f"{i}/{len(empenhos)} | "
            f"Sequencial: {empenho.get('Sequencial')}"
            f"Empenho: {empenho.get('Empenho')}"
        )
    
    # Chama o service pra LIQUIDAR
    liquidar_empenhos_service(empenhos)
    flash("Liquidação concluída", "success")

    return redirect(url_for("sistema_de_financas.liquidar_page"))

@sistema_de_financas_blueprint.route("/liquidar/baixar_modelo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def baixar_modelo_liquidar():

    if not CAMINHO_PLANILHA_MODELO_LIQUIDAR.exists():
        flash("A planilha modelo não foi encontrada", "warning")
        return redirect(url_for("sistema_de_financas.liquidar_page"))

    return send_file(CAMINHO_PLANILHA_MODELO_LIQUIDAR, as_attachment=True, download_name="Modelo_Liquidar.xlsx")




##############################
# Rotas Gerar Dare Geral
############################## 

@sistema_de_financas_blueprint.route("/gerar_dare",methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_page():

    status_lista=[
        "Pendente",
        "Enviado",
        "Todos"
    ]

    if request.method == "POST":
        diretorio= request.files.get("caminho_planilha_dare")

        if not diretorio or diretorio.filename == "":
            flash("Selecione um arquivo para importar.", "warning")
            return redirect(url_for("sistema_de_financas.gerar_dare_page"))

        caminho_planilha= CAMINHO_PLALINHA_DARE
        diretorio.save(caminho_planilha)

        session["caminho_planilha_dare"]= diretorio.filename
        flash("Planilha importada com sucesso!", "success")
        return redirect(url_for("sistema_de_financas.gerar_dare_page"))

    # GET
    data_dares= request.args.get("data_vencimento_dares")
    query= request.args.get("filtro-busca", "")
    status= request.args.get("filtro-status", "Pendente")

    registros= buscar_registros(CAMINHO_PLALINHA_DARE, query, status, "","DareGeral")
    return render_template("sistema_de_financas/gerar_dare/gerar_dare.html", registros=registros, data_dares=data_dares, query=query, status=status, status_lista=status_lista, nome_arq= session.get("caminho_planilha_dare"))

@sistema_de_financas_blueprint.route("/gerar_dare_automacao",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_automacao():
    caminho_planilha= CAMINHO_PLALINHA_DARE
    data_vencimento= request.form.get("data_vencimento_dares")

    if not data_vencimento:
        flash("Preencha o campo de data antes de gerar os DAREs.", "warning")
        return redirect(url_for("sistema_de_financas.gerar_dare_page"))

    ids_filtrados= request.form.getlist("buscar-ids")
    if not ids_filtrados:
        flash("Nenhum processo foi selecionado para gerar DARE.", "warning")
        return redirect(url_for("sistema_de_financas.gerar_dare_page"))

    ids_filtrados=[
        int(id)
        for id in ids_filtrados
    ]

    df= pd.read_excel(caminho_planilha, "DareGeral")
    df.columns= df.columns.str.strip()

    processos= []
    for linha_excel in ids_filtrados:
        row= df.iloc[linha_excel - 2]
        processo= row.to_dict()
        processo["id"]= linha_excel

        processos.append(processo)

    # chama o service
    resultado= gerar_dare_service(data_vencimento, processos)
    flash(resultado["message"], resultado["status"])

    return redirect(url_for("sistema_de_financas.gerar_dare_page"))

#####################################
# Rotas Gerar Rascunho OP FOLHA
#####################################
@sistema_de_financas_blueprint.route("/gerar_rascunho_folha",methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_rascunho_folha_page():

    rascunhos= []
    if request.method == "POST":
        
        arquivo= request.files.get("arquivo")

        if not arquivo or arquivo.filename == "":
            flash("Selecione um arquivo para importar!!!", "warning")
            return render_template("sistema_de_financas/gerar_rascunho_op_folha/gerar_rascunho_folha.html", rascunhos=rascunhos)

        arquivo.save(str(CAMINHO_PLANILHA_RASCUNHAR_FOLHA))
        df= pd.read_excel(CAMINHO_PLANILHA_RASCUNHAR_FOLHA, "Rascunhos")
        df.columns= df.columns.str.strip()
        df= df[df["Situação"].fillna("").str.lower().str.strip() != "ok"]

        rascunhos= df.to_dict(orient="records")

    return render_template("sistema_de_financas/gerar_rascunho_op_folha/gerar_rascunho_folha.html", rascunhos=rascunhos)


@sistema_de_financas_blueprint.route("/gerar_rascunho_folha/automacao",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_rascunho_folha_automacao():

    df= pd.read_excel(CAMINHO_PLANILHA_RASCUNHAR_FOLHA, "Rascunhos")
    df.columns= df.columns.str.strip()
    df= df[df["Situação"].fillna("").str.lower().str.strip() != "ok"]

    rascunhos= df.to_dict(orient="records")

    if not rascunhos:
        flash("Nenhum rascunho pendente para gerar.", "warning")
        return redirect(url_for("sistema_de_financas.gerar_rascunho_folha_page"))

    gerar_rascunho_folha_service(rascunhos)
    flash("Geração dos rascunhos concluída.", "success")
    return redirect(url_for("sistema_de_financas.gerar_rascunho_folha_page"))

#####################################
# ROTAS VERIFICAR CMDFS
#####################################
@sistema_de_financas_blueprint.route("/verificar_cmdf",methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def verificar_cmdf_page():
    
    resultados= []

    return render_template("sistema_de_financas/verificar_cmdf/verificar_cmdf.html", resultados=resultados)


@sistema_de_financas_blueprint.route("/verificar_cmdf",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def verificar_cmdf_automacao():

    # busca as cmdfs
    data_formulario= request.form.get("data_cmdf", "").strip()

    if data_formulario:
        try:
            data_consulta= datetime.strptime(data_formulario, "%Y-%m-%d").strftime("%d/%m/%Y")

        except ValueError:
            flash("Data informada inválida.", "danger")
            return redirect(url_for("sistema_de_financas.verificar_cmdf_page"))

    else:
        # Se não informar uma data, utilize hoje
        data_consulta= datetime.now().strftime("%d/%m/%Y")

    resultados= verificar_cmdf_service(data_consulta)

    # gera o excel para os mesmo resultados
    arquivo_excel= gerar_excel_cmdf(resultados)

    pasta = Path(current_app.instance_path) / "relatorios_cmdf"
    pasta.mkdir(parents=True, exist_ok=True)

    identificador = uuid4().hex # Identificador exclusivo para este relatório

    caminho = pasta / f"{identificador}.xlsx"

    caminho.write_bytes(arquivo_excel.getvalue()) # Salva os bytes produzidos pelo openpyxl
    session["relatorio_cmdf"]= identificador # Guarda somente o identificador na sessão
    session["data_relatorio_cmdf"]= data_consulta # guarda a data na sessão 

    if not resultados:
        flash("Nenhuma CMDF na data de hoje foi encontrada!!!", "warning")
        return redirect(url_for("sistema_de_financas.verificar_cmdf_page"))

    flash("Verificação das CMDFs concluida", "success")
    return render_template("sistema_de_financas/verificar_cmdf/verificar_cmdf.html", resultados=resultados, data_selecionada= data_formulario)

@sistema_de_financas_blueprint.route("/baixar_excel_cmdf",methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def baixar_excel_cmdf():

    identificador= session.get("relatorio_cmdf")
    
    # verifica se existe um relatório valido
    if not identificador or not re.fullmatch(r"[0-9a-f]{32}", identificador):
        abort(404, description= "Nenhum Excel disponível.")

    # monta o caminho do excel já gerado
    pasta= Path(current_app.instance_path) / "relatorios_cmdf"
    caminho= pasta / f"{identificador}.xlsx"

    if not caminho.is_file():
        abort(404, description="Arquivo Excel não encontrado.")

    data_relatorio= session.get("data_relatorio_cmdf")    
    if data_relatorio:
        data_arquivo= datetime.strptime(data_relatorio, "%d/%m/%Y").strftime("%d-%m-%Y")
    else:
        data_arquivo= datetime.now().strftime("%d-%m-%Y")
        
    return send_file(caminho, as_attachment=True, download_name=f"CMDFs_{data_arquivo}.xlsx", mimetype=("application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"))

#####################################
# ROTA MIGRAR SALDO
#####################################
@sistema_de_financas_blueprint.route("/migrar_saldo",methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def migrar_saldo_page():
    return render_template("sistema_de_financas/migrar_empenhos/migrar_saldo.html")


@sistema_de_financas_blueprint.route("/importar_empenhos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def importar_empenhos_page():

    try:
        arquivo= request.files.get("arquivo")
        
        if not arquivo or not arquivo.filename:
            return jsonify({"status": "error", "message": "Nenhuma planilha selecionada"}), 400

        if not arquivo.filename.lower().endswith(".xlsx"):
            return jsonify({"status": "error", "message": "Selecione um arquivo Excel (.xlsx)"}), 400

        # chama o service de importar
        sequenciais= importar_empenhos_service(arquivo)
        session["contexto_migracao"] = token_urlsafe(16)

        serializer = URLSafeTimedSerializer(current_app.secret_key, salt="migracao-empenhos")
        token_planilha = serializer.dumps({"contexto": session["contexto_migracao"], "sequenciais": sequenciais})

        return jsonify({"status": "success", "message": "Planilha importada com sucesso.", "total": len(sequenciais), "sequenciais": sequenciais, "token_planilha": token_planilha})

    except Exception as erro:
        return jsonify({"status": "error", "message": "Erro ao importar planilha"}), 500

@sistema_de_financas_blueprint.route("/consultar_empenhos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def consultar_empenhos_page():
    try:

        # Recebe os sequenciais selecionados pelo usuário
        dados = request.get_json(silent=True) or {}

        if not isinstance(dados, dict):
            return jsonify({"status": "error", "message": "Dados inválidos."}), 400

        sequenciais = dados.get("sequenciais", [])

        # Verifica se existem sequenciais selecionados
        if not isinstance(sequenciais, list) or not sequenciais:
            return jsonify({"status": "error", "message": "Selecione pelo menos um sequencial."}), 400

        # Valida os dados recebidos
        for item in sequenciais:

            if (not isinstance(item, dict) or not isinstance(item.get("sequencial"), str) or not item["sequencial"].isascii() or not item["sequencial"].isdigit() or not isinstance(item.get("naturezas"), list) or not item["naturezas"]):
                return jsonify({"status": "error", "message": "Dados do sequencial inválidos."}), 400

        resultados = consultar_empenhos_service(sequenciais)
        return jsonify({"status": "success", "message": "Processamento das consultas finalizado.", "resultados": resultados}), 200

    except Exception as erro:

        return jsonify({"status": "error", "message": "Erro ao consultar os empenhos"}), 500


@sistema_de_financas_blueprint.route("/migrar_empenhos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page():

    try:

        dados = request.get_json(silent=True) or {}

        migracoes = dados.get("migracoes", [])
        token_planilha = dados.get("token_planilha")

        if not isinstance(migracoes, list) or not migracoes:
            return jsonify({"status": "error", "message": "Nenhuma migração selecionada"}), 400

        if not token_planilha:
            return jsonify({"status": "error", "message": "Importe a planilha novamente."}), 400

        serializer = URLSafeTimedSerializer(current_app.secret_key, salt="migracao-empenhos")
        # Recupera os dados originais da importação
        dados_planilha = serializer.loads(token_planilha, max_age=7200)

        if dados_planilha["contexto"] != session.get("contexto_migracao"):
            raise ValueError("A importação não corresponde à sessão atual.")

        itens= {item["sequencial"]: item for item in dados_planilha["sequenciais"]}

        # valida as migrações recebidas
        for migracao in migracoes:
            
            if not isinstance(migracao, dict):
                raise ValueError("Migração inválida.")
            
            sequencial= migracao.get("sequencial")
            if not isinstance(sequencial, str) or sequencial not in itens:
                raise ValueError("Migração inválida.")

            for campo in ("de", "para"):
                
                codigo= str(migracao.get(campo, ""))
                if not codigo.isascii() or not codigo.isdigit():
                    raise ValueError("Natureza inválida.")

            valor= migracao.get("valor_centavos")
            if type(valor) is not int or valor <= 0:
                raise ValueError("Valor de migração inválido.")
                
        resultado = migrar_empenhos_service(migracoes, itens)
        return jsonify(resultado), 200

    except BadSignature:
        return jsonify({"status": "error", "message": "Importação inválida ou expirada. Importe novamente."}), 400

    except ValueError as erro:
        return jsonify({"status": "error", "message": str(erro)}), 409

    except Exception as erro:

        return jsonify({"status": "error", "message": "Erro ao preparar a migração."}), 500
    
