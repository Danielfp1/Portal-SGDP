# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback
from datetime import date,datetime
# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for

# Imports locais
from app.services.sistema_de_fcs.atualizar_tabelas_service import atualizar_tipadas
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.scripts.monitoramento_fcs.bots.processar_ocorrencias import processar_lote
from app.scripts.sistema_de_fcs.extrair_dados_base import extrair_dados_excel, dividir_em_lotes

from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_fcs_e_grat_blueprint= Blueprint('sistema_de_fcs_e_grat', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_fcs_e_grat_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    # Renderiza a página
    return render_template("sistema_de_fcs_e_grat/menu/home.html", nivel_acesso=nivel_acesso)



@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_gerais")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def gerenciar_gerais():

    status_inativa = request.args.get("status_inativa")
    nome_buscado = request.args.get("nome_buscado")
    page = int(request.args.get("page", 1))
    page_size = 15
    
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/gerenciar_gerais', json={"page": page, "page_size":page_size, "nome_buscado":nome_buscado, "status_inativa": status_inativa})
    
    data = response.json()
    categorias = data.get("categorias_paginadas", [])
    pages = data.get("total_paginas", 1)
    
    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")
    
    return render_template('sistema_de_fcs_e_grat/consultar_categorias_fcs/consultar_categorias_fcs.html', nivel_acesso=nivel_acesso, categorias=categorias, page=page, pages=pages, status_inativa=status_inativa, nome_buscado=nome_buscado)


@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_gerais/<int:geral_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def detalhes_geral(geral_id):
    response = requests_session.get(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_fcs/gerenciar_gerais/{geral_id}"
    )

    data = response.json()

    if data.get("status") != "success":
        return jsonify({
            "status": "error",
            "message": "Erro ao buscar categoria"
        }), 400

    return data.get("categoria")


@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_gerais/editar/<int:geral_id>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def editar_geral(geral_id):
    dados_json = {
        "nome": request.form.get("nome"),
        "tabela_referente": request.form.get("tabela_referente"),
        "qtde_esperada_vagas": request.form.get("qtde_esperada_vagas"),
        "valor_total_esperado": request.form.get("valor_total_esperado"),
        "status_inativa": request.form.get("status_inativa") == "1"
    }

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_fcs/gerenciar_gerais/editar/{geral_id}",
        json=dados_json
    )

    data = response.json()

    if data.get("status") != "success":
        flash("Erro ao editar categoria.", "error")
    else:
        flash("Categoria atualizada com sucesso.", "success")

    return redirect(url_for("sistema_de_fcs_e_grat.gerenciar_gerais"))


@sistema_de_fcs_e_grat_blueprint.route("/criar_geral", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def criar_geral():
    
    corpo_json = {
        "nome": request.form.get("nome"),
        "qtde_esperada_vagas": int(request.form.get("qtde_esperada_vagas")),
        "valor_total_esperado": float(request.form.get("valor_total_esperado")),
        "status_inativa": True if request.form.get("status_inativa") == "1" else False
    }

    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/criar_geral',
        json=corpo_json,
        headers={"Content-Type": "application/json"}
    )

    if response.status_code != 200:
        flash("Erro ao adicionar FC.", "error")

    return redirect(url_for('sistema_de_fcs_e_grat.gerenciar_gerais'))


@sistema_de_fcs_e_grat_blueprint.route("/get_lista_gerais")
@login_requerido()
def get_lista_gerais():
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/get_lista_gerais')
    data = response.json()
    if data.get("status") != "success":
        return ["Erro ao buscar categorias de FCs."]
    else:
        categorias = data.get("categorias", [])

    return categorias


@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_fcs")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def gerenciar_fcs():

    simbolo = request.args.get("simbolo")  
    status_inativa = request.args.get("status_inativa")
    page = int(request.args.get("page", 1))
    page_size = 20

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/gerenciar_fcs', json={"page": page, "page_size":page_size, "simbolo": simbolo,"status_inativa": status_inativa},headers={"Content-Type": "application/json"})

    data = response.json()
    FCs = data.get("FCs_paginadas", [])
    pages = data.get("total_paginas", 1)

    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    return render_template('sistema_de_fcs_e_grat/gerenciar_fcs/gerenciar_fcs.html',nivel_acesso=nivel_acesso, FCs=FCs, simbolo=simbolo, status_inativa=status_inativa, page=page, pages=pages)


@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_fcs/<int:fc_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def detalhes_fc(fc_id):
    response = requests_session.get(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_fcs/gerenciar_fcs/{fc_id}"
    )

    data = response.json()
    
    if data.get("status") != "success":
        flash("Erro ao buscar informações da FC.", "error")
        return jsonify({
            "status": "error",
            "message": "Erro ao buscar FC"
        })
    else:
        return data.get("fc")


@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_fcs/editar/<int:fc_id>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def editar_fc(fc_id):
    dados_json = {
        "id_geral": request.form.get("id_geral"),
        "tipo_ocorrencia": request.form.get("tipo_ocorrencia"),
        "descricao": request.form.get("descricao"),
        "simbolo": request.form.get("simbolo"),
        "cod_fc": request.form.get("cod_fc"),
        "valor_total": request.form.get("valor_total"),
        "qtde_vagas": request.form.get("qtde_vagas"),
        "obs": request.form.get("obs"),
        "possui_variavel": "possui_variavel" in request.form,
        "inclusao_calculo": "inclusao_calculo" in request.form,
        "status_inativa": "status_inativa" in request.form,
    }

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_fcs/gerenciar_fcs/editar/{fc_id}",
        json=dados_json
    )

    return redirect(url_for('sistema_de_fcs_e_grat.gerenciar_fcs'))


@sistema_de_fcs_e_grat_blueprint.route("/cadastrar_nova_fc", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def cadastrar_nova_fc():
    dados_json = {
        "id_geral": request.form.get("id_geral"),
        "tipo_ocorrencia": request.form.get("tipo_ocorrencia"),
        "descricao": request.form.get("descricao"),
        "simbolo": request.form.get("simbolo"),
        "cod_fc": request.form.get("cod_fc"),
        "valor_total": request.form.get("valor_total"),
        "qtde_vagas": request.form.get("qtde_vagas"),
        "obs": request.form.get("obs"),
        "possui_variavel": "possui_variavel" in request.form,
        "inclusao_calculo": "inclusao_calculo" in request.form,
        "status_inativa": "status_inativa" in request.form
    }
    
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/cadastrar_nova_fc', json=dados_json, headers={"Content-Type": "application/json"})
    data = response.json()
    if data.get("status") != "success":
        flash("Erro ao cadastrar nova FC.")
    else:
        flash("FC cadastrada com sucesso!", "success")
    
    return redirect(url_for('sistema_de_fcs_e_grat.gerenciar_fcs'))


@sistema_de_fcs_e_grat_blueprint.route("/consultar_historico")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def consultar_historico():
    page = request.args.get("page", 1, type=int)
    page_size = 20

    mes = request.args.get("mes")
    ano = request.args.get("ano")
    tipologia = request.args.get("tipologia")
    nome_ou_cpf_buscado = request.args.get("nome_ou_cpf_buscado", "").strip()

    response = requests_session.get(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/consultar_historico',
        json={"mes": mes, "ano": ano, "nome_ou_cpf_buscado": nome_ou_cpf_buscado, "tipologia": tipologia, "page": page, "page_size": page_size},
        headers={"Content-Type": "application/json"}
    )

    data = response.json()

    historicos = data.get("historico_paginado", [])
    pages = data.get("total_paginas", 1)

    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    return render_template(
        'sistema_de_fcs_e_grat/consultar_historico/consultar_historico.html',
        nivel_acesso=nivel_acesso,
        historicos=historicos,
        page=page,
        pages=pages,
        mes=mes,
        ano=ano,
        ano_atual=datetime.now().year,
        nome_ou_cpf_buscado=nome_ou_cpf_buscado,
        tipologia=tipologia
    )


@sistema_de_fcs_e_grat_blueprint.route("/consultar_historico/<int:historico_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def consultar_historico_detalhes(historico_id):

    response = requests_session.get(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/consultar_historico/{historico_id}',
        headers={"Content-Type": "application/json"}
    )

    data = response.json()
    
    if data.get("status") != "success":
        flash("Erro ao buscar detalhes do histórico.", "error")
        return redirect(url_for('sistema_de_fcs_e_grat.consultar_historico'))
    else:
        return data.get("historico")


@sistema_de_fcs_e_grat_blueprint.route("/analise_de_afastamento")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def analise_de_afastamento():
    
    # Os usuario vai escolher e aqui nos vamos pegar os filtros!
    mes = request.args.get("mes", type=int)
    ano = request.args.get("ano", type=int)
    tipo_ocorrencia = request.args.get("tipo_ocorrencia", "")
    tipo_gratificacao = request.args.get("tipo_gratificacao", "")
    nome_servidor = request.args.get("nome_servidor", "")
    page = request.args.get('page', default=1, type=int)

    dados_json = {
        "mes": mes,
        "ano": ano,
        "tipo_ocorrencia": tipo_ocorrencia,
        "tipo_gratificacao": tipo_gratificacao,
        "nome_servidor": nome_servidor,
        "page": page,
        "page_size": 20
    }

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/analise_de_afastamento', json=dados_json, headers={"Content-Type": "application/json"})
    data = response.json()
    
    servidores = data.get("servidores", [])
    gratificacoes = data.get("gratificacoes", [])
    pages = data.get("paginas_total", 1)
        
    return render_template(
        'sistema_de_fcs_e_grat/analise_de_afastamento/analise_de_afastamento.html',
        servidores=servidores,
        gratificacoes=gratificacoes,
        mes=mes,
        ano=ano,
        nome_servidor=nome_servidor,
        tipo_ocorrencia=tipo_ocorrencia,
        tipo_gratificacao=tipo_gratificacao,
        current_year=date.today().year,
        page=page,
        pages=pages
    )
    
@sistema_de_fcs_e_grat_blueprint.route("/atualizar_tabelas")
@login_requerido()
@acesso_requerido(
    sistema="Sistema de FCs e GRAT",
    descricao_nivel_minimo="Usuário"
)
def listar_atualizacoes_tabelas():
    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/get_lista_atualizacoes_tabelas'
        )

        data = response.json()

        if data.get("status") != "success":
            flash(data.get("message", "Erro ao carregar dados."), "error")
            lista_atualizacoes = []
        else:
            lista_atualizacoes = data.get("lista_atualizacoes", [])

        return render_template(
            "sistema_de_fcs_e_grat/atualizar_tabelas/atualizar_tabelas.html",
            lista_atualizacoes=lista_atualizacoes
        )

    except Exception as e:
        logging.error('Erro ao listar as tabelas para atualização: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao comunicar com o backend.", "error")
        return render_template(
            "sistema_de_fcs_e_grat/atualizar_tabelas/atualizar_tabelas.html",
            lista_atualizacoes=[]
        )


@sistema_de_fcs_e_grat_blueprint.route("/atualizar_tabelas/<int:tabela_id>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def atualizar_tabela(tabela_id):
    try:
        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/atualizar_tabela/{tabela_id}'
        )

        data = response.json()

        if data.get("status") != "success":
            flash(data.get("message", "Erro ao realizar atualização."), "error")
            return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))
        
        if data.get("tabela") == "Coluna Detalhes na Ocorrencia":
            # redireciona pra rota que vai disparar os lotes
            return redirect(url_for("sistema_de_fcs_e_grat.atualizar_ocorrencias_por_lote"))
        
        elif data.get("tabela") == "Tabela Base":
            # rota que lê o excel e processa os lotes
            return redirect(url_for("sistema_de_fcs_e_grat.atualizar_base_por_lote"))

        elif data.get("tabela") == "Tabela Tipada":
            atualizar_tipadas()
        
        else:
            flash("Atualização realizada com sucesso!", "success")
            return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))


    except Exception as e:
        logging.error('Erro ao atualizar a tabela: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao comunicar com o backend.", "error")
        return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))


@sistema_de_fcs_e_grat_blueprint.route("/atualizar_tabelas/atualizar_ocorrencias_por_lote", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def atualizar_ocorrencias_por_lote():
    try:
        while True:
            lote = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/get_lote_ocorrencias_para_atualizar', params={"limit": 100}).json()

            # Erro da API ao buscar o lote não é o fim da fila
            if lote.get("status") != "success":
                flash(lote.get("message", "Erro ao buscar o lote de ocorrências."), "error")
                return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

            ocorrencias = lote.get("ocorrencias", [])

            if not ocorrencias:
                response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/finalizar_processamento_ocorrencias')
                data = response.json()

                if data.get("status") != "success":
                    flash("Erro ao finalizar processamento das ocorrências.", "error")
                else:
                    flash("Atualização de ocorrências concluída com sucesso.", "success")
                return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

            # passar a quantidade de threads desejada
            resultados = processar_lote(ocorrencias, num_threads=5)

            # Nenhuma thread entrou no RHNet; para aqui para não buscar o mesmo lote para sempre
            if not resultados:
                flash("Não foi possível entrar no RHNet. Tente de novo mais tarde; as ocorrências que faltam continuam na fila.", "error")
                return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

            response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/retornar_resultado_ocorrencias', json={"resultados": resultados})
            data = response.json()

            if data.get("status") != "success":
                flash("Erro ao processar lote de ocorrências.", "error")
                return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

    except Exception as e:
        logging.error('Erro ao atualizar as ocorrências por lote: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao atualizar as ocorrências. O que já foi processado ficou gravado; clique em Atualizar de novo para continuar.", "error")
        return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))


@sistema_de_fcs_e_grat_blueprint.route("/atualizar_tabelas/atualizar_base_por_lote", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def atualizar_base_por_lote():
    try:
        dados = extrair_dados_excel()

        # Sem dados, a planilha do mês não existe ou não foi lida; a Base não é marcada como atualizada
        if not dados:
            flash("Não foi possível ler a planilha da Base do mês atual (Base Calculos para Envio). Confira se ela está na pasta de Gratificações do mês, no Z:.", "error")
            return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

        lotes = dividir_em_lotes(dados, tamanho_lote=500)

        for lote in lotes:
            response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/inserir_lote_base', json={"lote": lote})
            data = response.json()

            if data.get("status") != "success":
                flash("Erro ao processar lote de atualização.", "error")
                return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/finalizar_atualizacao_base')
        data = response.json()

        if data.get("status") != "success":
            flash("Erro ao finalizar atualização.", "error")
        else:
            flash("Atualização da base concluída com sucesso.", "success")
        return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))

    except Exception as e:
        logging.error('Erro ao atualizar a Base por lote: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao atualizar a Base.", "error")
        return redirect(url_for("sistema_de_fcs_e_grat.listar_atualizacoes_tabelas"))