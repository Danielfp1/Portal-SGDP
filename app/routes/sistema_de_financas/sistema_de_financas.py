# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

import pandas as pd
import json
import os
# Imports de Terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session, send_file
from pathlib import Path

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_financas.sistema_de_financas import gerar_dare_financeiro, buscar_registros, liquidar_folha_service, liquidar_empenhos_service, service_buscar_rascop, service_baixar_rascops, service_enviar_rascop

################################################################################################################################################################################################
# Globais
################################################################################################################################################################################################

# Rota
sistema_de_financas_blueprint = Blueprint('sistema_de_financas', __name__)

# Caminhos planilhas
CAMINHO_PLANILHA_DARE= Path(r"Z:\SPF\GOF\Dares Folha\ControleEmissãoDARE.xlsx")
CAMINHO_PLANILHA_LIQUIDAR_FOLHA= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar Folha\ControleLiquidarFolha.xlsx")
CAMINHO_PLANILHA_LIQUIDAR= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar\ControleLiquidar.xlsx") 

# Caminhos Planilha Modelos
CAMINHO_PLANILHA_MODELO_LIQUIDAR= Path(r"Z:\SPF\GOF\Automações Gerof\Planilhas Modelo\ControleLiquidarGeral.xlsx")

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
    
###################
# Rotas Gerar Dare
###################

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

        caminho_planilha = CAMINHO_PLANILHA_DARE

        diretorio.save(caminho_planilha)


        registros = buscar_registros(caminho_planilha, "", "Pendente", "")
        session["caminho_planilha_ressarcimento"]= diretorio.filename
        return render_template("sistema_de_financas/gerar_dare/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, nome_arq=diretorio.filename, status_lista=status_lista)

    data_liq= request.args.get("data_vencimento_liquido")
    data_dares= request.args.get("data_vencimento_dares")
    query= request.args.get("filtro-busca")
    status= request.args.get("filtro-status", "Pendente") 
    competencia= request.args.get("filtro-mes")

    registros = buscar_registros(CAMINHO_PLANILHA_DARE, query, status, competencia)

    return render_template("sistema_de_financas/gerar_dare/gerar_dare_ressarcimento.html", registros=registros, data_liq=data_liq, data_dares=data_dares, query=query, status=status, competencia=competencia, status_lista=status_lista)
     

@sistema_de_financas_blueprint.route("/gerar_dare_ress_automacao",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def gerar_dare_ress_automacao():

    ids_filtrados = request.form.getlist("buscar-ids")
    print("IDS FILTRADOS:", ids_filtrados)

    caminho_planilha = CAMINHO_PLANILHA_DARE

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

    # Transforma a planilha em uma lista
    empenhos= df.to_dict("records")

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


################################
# Rotas Rascunho de OP
################################
@sistema_de_financas_blueprint.route("/enviar_documentos_sei", methods=["GET","POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def enviar_documentos_sei_page():

    # Recupera os rascunhos adicionados anteriormente
    registros= session.get("rascunhos_sei", [])

    if request.method == "POST":
        # Pega o número do processo no campo
        processo= request.form.get("processo")

        # Recebeu o processo
        if processo:
            processo= processo.strip()
            print("PROCESSO RECEBIDO:", processo)

        try:
            # Chama o service
            # Consua o SIOF e retorna a lista dos Rascunhos para aquele processo
            rascunhos_encontrados= service_buscar_rascop(processo)
            print("RASCUNHOS RETORNADOS PELO SERVICE:")
            print(rascunhos_encontrados)  

            if not rascunhos_encontrados:
                flash(f"Nenhum rascunho encontrado para o processo: {processo}", "warning")

                return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

            # Junta os rascunhos encontrados aos que ja foram adicionados à lista
            registros.extend(rascunhos_encontrados)

            # Atualiza a sessão para manter salvo os rascunhos
            session["rascunhos_sei"]= registros
            flash(f"{len(rascunhos_encontrados)} rascunho(s) encontrados para o processo", "success")

        except Exception as e:
            print("ERRO AO BUSCAR RASCUNHOS:", e)
            flash(f"Erro au buscar rascunhos para o processo {processo}: {str(e)}", "danger")
         # evita que o form seja enviado novamente apos atualizar
        return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

    return render_template("sistema_de_financas/enviar_documentos_sei/enviar_documentos_sei.html",rascunhos=registros)


@sistema_de_financas_blueprint.route("/enviar_documentos_sei/baixar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def baixar_rascop():
    # Buscar os rascunhos que estão atualmente
    rascunhos= session.get("rascunhos_sei", [])

    if not rascunhos:
        flash("Nenhum rascunho foi adicionado para download.", "warning")
        return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

    try:
        print(f"INICIANDO DOWNLOAD DE {len(rascunhos)} RASCUNHO(S)")
        # Envia a lista de rascunho para o service:
        service_baixar_rascops(rascunhos)

        for rascunho in rascunhos:
            rascunho["Baixado"]= True

        session["rascunhos_sei"]= rascunhos
        flash(f"{len(rascunhos)} rascunho(s) baixado(s) com sucesso.", "success")

    except Exception as e:
        print("ERRO AO BAIXAR RASCUNHOS:", str(e))
        flash(f"Erro ao baixar os rascunhos: {str(e)}", "danger")

    return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

@sistema_de_financas_blueprint.route("/enviar_documentos_sei/enviar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def enviar_rascop():

    rascunhos= session.get("rascunhos_sei", [])

    if not rascunhos:
        flash("Nenhum rascunho foi adicionara para ser enviado!", "warning")
        return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

    # Verifica se tem algum rascunho sem ser baixado
    if any(not rascunho.get("Baixado") for rascunho in rascunhos):
        flash("Existem rascunhos que ainda não foram baixados.", "warning")
        return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))

    # Envia os rascunhos para enviar
    resultados= service_enviar_rascop(rascunhos)
    print("\nRESULTADO DOS ENVIOS:")
    for resultado in resultados:
        print(resultado)

    rascunhos_enviados={
        str(resultado["rascunho"])
        for resultado in resultados
        if resultado["status"] == "success"
    }

    for numero_rascunho in rascunhos_enviados:
        caminho_pdf=(rf"Z:\SPF\GOF\Automações Gerof\ControleEnviarRascop\rascunhos baixados\{numero_rascunho}.pdf")

        if os.path.exists(caminho_pdf):
            os.remove(caminho_pdf)
            print(f"PDF Removido:{caminho_pdf}")


    # Guarda os rascunhos que não foram enviados para recarregar nas pagina
    rascunhos_restantes= [
        rascunhos 
        for rascunho in rascunhos
        if str(rascunho["Rascunho"]) not in rascunhos_enviados
    ]

    # Atualiza a sessão
    session["rascunhos_sei"]= rascunhos_restantes
    
    flash(f"{len(rascunhos)} rascunho(s) enviado(s) com sucesso.", "success")
    return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))


# ROTA LIMPAR LISTA
@sistema_de_financas_blueprint.route("/enviar_documentos_sei/limpar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Finanças", descricao_nivel_minimo="Usuário")
def limpar_rascunhos_sei():

    # Recupera os rascunhos salvo na sessão
    rascunhos= session.get("rascunhos_sei", [])

    # Busca o rascunho especifico para remover apenas ele
    numero_rascunho= request.form.get("rascunho")

    #-----------------------------
    # Remover apenas 1 rascunho
    #-----------------------------
    if numero_rascunho:

        rascunhos_restantes= [
            rascunho
            for rascunho in rascunhos
            if str(rascunho["Rascunho"]) != str(numero_rascunho)
        ]

        # Atualiza a sessão mantendo os demais
        session["rascunhos_sei"]= rascunhos_restantes
        session.modified= True

    #-----------------------------
    # Limpar a lista
    #-----------------------------

    else:
        session.pop("rascunhos_sei", None)

    return redirect(url_for("sistema_de_financas.enviar_documentos_sei_page"))