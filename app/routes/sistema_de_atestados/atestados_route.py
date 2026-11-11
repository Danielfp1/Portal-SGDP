# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime
import unicodedata
from holidays import Brazil
import ast
from pathlib import Path
import io

DIAS_SEMANA = {
    "Monday": "Segunda-feira",
    "Tuesday": "Terça-feira",
    "Wednesday": "Quarta-feira",
    "Thursday": "Quinta-feira",
    "Friday": "Sexta-feira",
    "Saturday": "Sábado",
    "Sunday": "Domingo",
}

MESES = {
    "January": "Janeiro",
    "February": "Fevereiro",
    "March": "Março",
    "April": "Abril",
    "May": "Maio",
    "June": "Junho",
    "July": "Julho",
    "August": "Agosto",
    "September": "Setembro",
    "October": "Outubro",
    "November": "Novembro",
    "December": "Dezembro",
}

# Imports de terceiros
from flask import flash, jsonify, redirect, request, url_for, render_template, session, send_file
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.sistema_de_atestados import (
    buscar_unidades,
    buscar_solicitacao,
    buscar_chefia_unidade,
    buscar_vinculos_usuario,
    cadastrar_solicitacao,
    buscar_justificativas,
    verificar_limite_atestados,
    editar_solicitacao,
    deletar_solicitacao,
    buscar_solicitacao_analise,
    analisar_solicitacao,
    buscar_aguardando_lancamento,
    verificar_arquivos,
    visualizar_arquivo,
    encaminhar_email_solicitacao,
    buscar_referencia,
    verificar_mesma_data_inicio,
    exportar_solicitacoes_excel,
    buscar_servidores_cadastro_terceiro_autorizado
)
from app.services.sistema_de_atestados.lancar_rhnet import incluir_rhnet

################################################################################################################################################################################################
# Rotas de Solicitações
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route('/solicitacao', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def solicitacao_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados do usuário.

    Returns:
        render_template: Template HTML da página de solicitações do usuário.
    """

    try:
        hoje = date.today()
        
        # Busca os vínculos do usuário para o select
        data = buscar_vinculos_usuario(session["usuario"]["servidor_id"])

        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        vinculos_usuario = data.get("data")
            
        # Busca solicitações do usuário
        dados = buscar_solicitacao(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        todas_solicitacoes = dados.get("data", [])
        
        solicitacoes_gerais = [
            s for s in todas_solicitacoes if s["status"] != "RHNet"
        ]
        solicitacoes_ocorrencias = [
            s for s in todas_solicitacoes if s["status"] == "RHNet"
        ]

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao.html",
            hoje=hoje,
            vinculos_usuario=vinculos_usuario,
            linhas_solicitacoes=solicitacoes_gerais,
            linhas_ocorrencias=solicitacoes_ocorrencias,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash('Erro ao buscar solicitações de atestado.', 'error')
        logging.error(f'Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))

@sistema_de_atestados_blueprint.route("/solicitacoes_unidade", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def solicitacoes_unidade_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados do usuário.

    Returns:
        render_template: Template HTML da página de solicitações do usuário.
    """

    try:
        hoje = date.today()

        # Busca informações relevantes para a consulta 
        nivel_acesso = get_nivel_acesso_usuario("Sistema de Atestados")
        mdl = request.args.get("mdl", session['modulacao']['unidade']['mdl'])

        # Busca as unidades de acordo com o nivel do usuário
        response = buscar_unidades(session['servidor']['id'], nivel_acesso, session['modulacao']['unidade']['mdl'], rota="consulta_solicitacoes_unidade")

        if response["status"] == "error":
            flash(response["message"], response["status"])
            return redirect(url_for("sistema_de_atestados.home_page"))

        unidades = response["unidades"]

        # Busca solicitações do usuário
        dados = buscar_solicitacao(mdl=mdl)

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        todas_solicitacoes = dados.get("data", [])

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacoes_unidade.html",
            hoje=hoje,
            solicitacoes=todas_solicitacoes,
            unidade_atual=int(mdl),
            unidades=unidades,
            voltar_href=url_for("sistema_de_atestados.home_page"),
            nivel_acesso=nivel_acesso
        )

    except Exception as e:
        flash("Erro ao buscar solicitações de atestado.", "error")
        logging.error(f"Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))

@sistema_de_atestados_blueprint.route("/solicitacoes_unidade/exportar", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def solicitacoes_unidade_export():
    try:
        mdl = request.args.get("mdl", session['modulacao']['unidade']['mdl'])
        
        response = exportar_solicitacoes_excel(mdl=mdl)

        if isinstance(response, dict) and response.get("status") == "error":
            flash(response["message"], "error")
            return redirect(url_for("sistema_de_atestados.solicitacoes_unidade_page", mdl=mdl))

        content_disposition = response.headers.get("Content-Disposition", "")
        filename = f"solicitacoes_unidade_{mdl}.xlsx"
        if "filename=" in content_disposition:
            filename = content_disposition.split("filename=")[1].strip('"')

        return send_file(
            io.BytesIO(response.content),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        flash("Erro ao exportar solicitações para o Excel.", "error")
        logging.error(f"Erro na exportação Excel: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.solicitacoes_unidade_page", mdl=mdl))

@sistema_de_atestados_blueprint.route('/ajax_buscar_chefe_unidade', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_buscar_chefe_unidade():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna o chefe da unidade de cada vínculo passado na requisição.
    """

    vinculo = request.args.get("vinculo", default=None, type=str)

    chefia_unidade = buscar_chefia_unidade(vinculo)

    if chefia_unidade["status"] == "error":
        logging.error(f"{chefia_unidade['message']} - {chefia_unidade['traceback']}")
        flash(chefia_unidade["message"], chefia_unidade["status"])
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

    return jsonify(chefia_unidade)

@sistema_de_atestados_blueprint.route('/ajax_verificar_limite_atestados', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_verificar_limite_atestados():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna se o vínculo selecionado está dentro do limite de atestados.
    """

    solicitacaoId = request.args.get("solicitacao_id", default=None, type=str)
    if solicitacaoId == "":
        solicitacaoId = None
    vinculo = request.args.get("vinculo", default=None, type=str)
    data = request.args.get("data", default=None, type=str)
    duracaoPeriodo = request.args.get("duracao_periodo", default="0", type=str)
    if duracaoPeriodo == "":
        duracaoPeriodo = "0"
    minutos = request.args.get("minutos", default=0, type=int)
    tipoPeriodo = request.args.get("tipo_periodo", default=None, type=str)
    categoria_atestado = request.args.get("categoria_atestado", default=None, type=str)

    resultado_verificacao = verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, minutos, tipoPeriodo, categoria_atestado)

    if resultado_verificacao["status"] == "error":
        logging.error(
            f"{resultado_verificacao['message']} - {resultado_verificacao['traceback']}"
        )
        flash(resultado_verificacao["message"], resultado_verificacao["status"])
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )
    
    resultado_verificacao['atestado_mesma_data'] = verificar_mesma_data_inicio(solicitacaoId, vinculo, data)['resultado']

    return jsonify(resultado_verificacao)

@sistema_de_atestados_blueprint.route('/criar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def criar_solicitacao_page():
    """
    Rota para a página de cadastro de nova solicitação de atestado.

    Returns:
        render_template: Template HTML da página de criação de solicitação.
    """

    try:
        hoje = date.today()

        if request.method == 'GET':
            
            data = buscar_vinculos_usuario(session["usuario"]["servidor_id"])

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            vinculos_usuario = data.get("data")

            for vinculo in vinculos_usuario:

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", vinculo.get("situacao_vinculo", "").lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = "temporario"
                else:
                    tipo = "efetivo/comissionado"

                vinculo["tipo_vinculo"] = tipo

            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")

            feriados = [data.strftime("%Y-%m-%d") for data in feriados_list]

            return render_template(
                "sistema_de_atestados/solicitacao/criar_solicitacao.html",
                hoje=hoje,
                vinculos_usuario=vinculos_usuario,
                feriados=feriados,
                voltar_href=url_for("sistema_de_atestados.solicitacao_page"),
            )

        if request.method == "POST":
            vinculos = request.form.getlist("vinculo[]")
            categoria_atestado = request.form.get("categoria", default=None)
            parentesco = request.form.get("parentesco", default=None)
            data_inicio = request.form.get("data_inicio", default=None)
            duracao_periodo = request.form.get("duracao_periodo", default=None)
            tipo_periodo = request.form.get("tipo_periodo", default=None)
            minutos = request.form.get("minutos", type=int, default=0) if tipo_periodo == "horas" else 0
            nome_profissional = request.form.get("nome_profissional", default=None)
            registro_profissional = request.form.get("registro_profissional", default=None)
            especialidade = request.form.get("especialidade", default=None)
            data_consulta = request.form.get("data_consulta", default=None)
            
            entrega_fora_do_prazo = request.form.get("entrega_fora_do_prazo", default=None)
            entrega_fora_do_prazo = True if entrega_fora_do_prazo == "True" else False

            justificativa = request.form.get("justificativa", default=None)
            if not justificativa:
                justificativa = None

            atestado_file = request.files.get("atestado_file")
            parentesco_file = request.files.get("parentesco_file")

            solicitacoes_agrupadas = {}

            for vinculo_id in vinculos:
                info_chefia = buscar_chefia_unidade(vinculo_id)

                if info_chefia["status"] == "error":
                    logging.error(f"{info_chefia['message']} - {info_chefia['traceback']}")
                    flash(info_chefia["message"], info_chefia["status"])
                    return redirect(url_for("sistema_de_atestados.solicitacao_page", **request.args))

                chave_unidade = info_chefia.get("nome_unidade")
                carga_horaria = info_chefia.get("carga_horaria_vinculo")

                chave_agrupamento = (chave_unidade, carga_horaria)
                
                # Define se a solicitação será enviada para análise da chefia da unidade ou para a unidade superior.
                if info_chefia["message"] == "O usuário é o chefe da unidade." or info_chefia["message"] == "Encaminhamento exceção detectado.":
                    unidade_analise = info_chefia.get("mdl_unidade_superior")
                    unidade_analise_nome = info_chefia.get("nome_unidade_superior")
                else:
                    unidade_analise = info_chefia.get("mdl_unidade")
                    unidade_analise_nome = info_chefia.get("nome_unidade")

                if chave_agrupamento not in solicitacoes_agrupadas:
                    solicitacoes_agrupadas[chave_agrupamento] = {
                        "vinculos": [],
                        "unidade_analise": unidade_analise,
                        "unidade_analise_nome": unidade_analise_nome,
                        "responsaveis": info_chefia.get("responsaveis")
                    }

                solicitacoes_agrupadas[chave_agrupamento]["vinculos"].append({
                    "vinculo_id": vinculo_id,
                    "vinculo": info_chefia.get("vinculo"),
                    "cargo": info_chefia.get("cargo")
                })

            for (unidade, carga_horaria), dados in solicitacoes_agrupadas.items():
                
                status_cadastro = cadastrar_solicitacao(
                    dados["vinculos"],
                    categoria_atestado,
                    parentesco,
                    data_inicio,
                    duracao_periodo,
                    minutos,
                    tipo_periodo,
                    carga_horaria,
                    nome_profissional,
                    registro_profissional,
                    especialidade,
                    data_consulta,
                    dados["unidade_analise"],
                    justificativa,
                    atestado_file,
                    parentesco_file,
                    session["servidor"]["cpf"],
                    entrega_fora_do_prazo
                )

                if status_cadastro["status"] == "error":
                    logging.error(
                        f"{status_cadastro['message']} - {status_cadastro['traceback']}"
                    )
                    flash(status_cadastro["message"], status_cadastro["status"])
                    return redirect(
                        url_for("sistema_de_atestados.solicitacao_page", **request.args)
                    )
                    
                encaminhar_email_solicitacao(dados["vinculos"], categoria_atestado, parentesco, data_inicio, duracao_periodo, minutos, tipo_periodo, data_consulta, dados["unidade_analise"], dados["unidade_analise_nome"], dados["responsaveis"], session["servidor"]["cpf"], 'cadastro')

            flash("Solicitação cadastrada com sucesso!", "success")
                
            return redirect(
                url_for(f"sistema_de_atestados.solicitacao_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de criação de solicitação.", "error")
        logging.error(f"Erro ao criar solicitação: {str(e)}\n{traceback.format_exc()}")
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/criar_solicitacao_terceirizado", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def criar_solicitacao_terceirizado_page():
    """
    Rota para a página de cadastro terceirizado de uma nova solicitação de atestado.

    Returns:
        render_template: Template HTML da página de criação de solicitação.
    """

    try:
        hoje = date.today()

        if request.method == "GET":

            mdl = request.args.get("mdl")

            response = buscar_servidores_cadastro_terceiro_autorizado(mdl)

            # Verifica se a requisição foi bem sucedida
            if response["status"] == "error":
                logging.error(f"{response['message']} - {response['traceback']}")
                flash(response["message"], response["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacoes_unidade_page", **request.args)
                )

            servidores = response["dados"]
            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")

            feriados = [data.strftime("%Y-%m-%d") for data in feriados_list]

            return render_template(
                "sistema_de_atestados/solicitacao/criar_solicitacao_terceirizado.html",
                hoje=hoje,
                servidores=servidores,
                feriados=feriados,
                voltar_href=url_for("sistema_de_atestados.solicitacoes_unidade_page"),
            )

        if request.method == "POST":
            vinculos = request.form.getlist("vinculo[]")
            cpf = request.form.get("cpf")
            categoria_atestado = request.form.get("categoria", default=None)
            parentesco = request.form.get("parentesco", default=None)
            data_inicio = request.form.get("data_inicio", default=None)
            duracao_periodo = request.form.get("duracao_periodo", default=None)
            tipo_periodo = request.form.get("tipo_periodo", default=None)
            minutos = request.form.get("minutos", type=int, default=0) if tipo_periodo == "horas" else 0
            nome_profissional = request.form.get("nome_profissional", default=None)
            registro_profissional = request.form.get("registro_profissional", default=None)
            especialidade = request.form.get("especialidade", default=None)
            data_consulta = request.form.get("data_consulta", default=None)
            
            entrega_fora_do_prazo = request.form.get("entrega_fora_do_prazo", default=None)
            entrega_fora_do_prazo = True if entrega_fora_do_prazo == "True" else False

            justificativa = request.form.get("justificativa", default=None)
            if not justificativa:
                justificativa = None

            atestado_file = request.files.get("atestado_file")
            parentesco_file = request.files.get("parentesco_file")

            solicitacoes_agrupadas = {}

            for vinculo_id in vinculos:
                info_chefia = buscar_chefia_unidade(vinculo_id)

                if info_chefia["status"] == "error":
                    logging.error(f"{info_chefia['message']} - {info_chefia['traceback']}")
                    flash(info_chefia["message"], info_chefia["status"])
                    return redirect(url_for("sistema_de_atestados.solicitacoes_unidade_page", **request.args))

                chave_unidade = info_chefia.get("nome_unidade")
                carga_horaria = info_chefia.get("carga_horaria_vinculo")

                chave_agrupamento = (chave_unidade, carga_horaria)
                
                # Define se a solicitação será enviada para análise da chefia da unidade ou para a unidade superior.
                if info_chefia["message"] == "O usuário é o chefe da unidade.":
                    unidade_analise = info_chefia.get("mdl_unidade_superior")
                    unidade_analise_nome = info_chefia.get("nome_unidade_superior")
                else:
                    unidade_analise = info_chefia.get("mdl_unidade")
                    unidade_analise_nome = info_chefia.get("nome_unidade")

                if chave_agrupamento not in solicitacoes_agrupadas:
                    solicitacoes_agrupadas[chave_agrupamento] = {
                        "vinculos": [],
                        "unidade_analise": unidade_analise,
                        "unidade_analise_nome": unidade_analise_nome,
                        "responsaveis": info_chefia.get("responsaveis")
                    }
                    
                solicitacoes_agrupadas[chave_agrupamento]["vinculos"].append({
                    "vinculo_id": vinculo_id,
                    "vinculo": info_chefia.get("vinculo"),
                    "cargo": info_chefia.get("cargo")
                })

            for (unidade, carga_horaria), dados in solicitacoes_agrupadas.items():
                
                status_cadastro = cadastrar_solicitacao(
                    dados["vinculos"],
                    categoria_atestado,
                    parentesco,
                    data_inicio,
                    duracao_periodo,
                    minutos,
                    tipo_periodo,
                    carga_horaria,
                    nome_profissional,
                    registro_profissional,
                    especialidade,
                    data_consulta,
                    dados["unidade_analise"],
                    justificativa,
                    atestado_file,
                    parentesco_file,
                    cpf,
                    entrega_fora_do_prazo,
                    True
                )

                if status_cadastro["status"] == "error":
                    logging.error(
                        f"{status_cadastro['message']} - {status_cadastro['traceback']}"
                    )
                    flash(status_cadastro["message"], status_cadastro["status"])
                    return redirect(
                        url_for("sistema_de_atestados.solicitacoes_unidade_page", **request.args)
                    )

                encaminhar_email_solicitacao(dados["vinculos"], categoria_atestado, parentesco, data_inicio, duracao_periodo, minutos, tipo_periodo, data_consulta, dados["unidade_analise"], dados["unidade_analise_nome"], dados["responsaveis"], session["servidor"]["cpf"], 'cadastro')

            flash("Solicitação cadastrada com sucesso!", "success")

            return redirect(
                url_for(f"sistema_de_atestados.solicitacoes_unidade_page", **request.args)
            )

    except Exception as e:
        flash(f"Erro na rota de criação de solicitação. - {str(e)}", "error")
        logging.error(f"Erro ao criar solicitação: {str(e)}\n{traceback.format_exc()}")
        return redirect(
            url_for("sistema_de_atestados.solicitacoes_unidade_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/buscar_vinculos_servidor", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def buscar_vinculos_servidor():
    """
    Endpoint responsável por buscar os vinculos de um servidor de acordo com o servidor_id informado
    """

    servidor_id = request.json.get("servidor_id")

    if not servidor_id:
        return {"status": "error", "message": "Não foi informado o servidor_id."}, 404

    data = buscar_vinculos_usuario(servidor_id)

    # Verifica se a requisição foi bem sucedida
    if data["status"] == "error":
        logging.error(f"{data['message']} - {data['traceback']}")
        flash(data["message"], data["status"])
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

    vinculos_usuario = data.get("data")

    for vinculo in vinculos_usuario:

        situacao_vinculo_normalizado = (
            unicodedata.normalize(
                "NFD", vinculo.get("situacao_vinculo", "").lower()
            )
            .encode("ascii", "ignore")
            .decode("utf-8")
        )

        if "temporario" in situacao_vinculo_normalizado:
            tipo = "temporario"
        else:
            tipo = "efetivo/comissionado"

        vinculo["tipo_vinculo"] = tipo

        return {"message": "Vinculo(s) buscados com sucesso!", "status": "success", "dados": vinculos_usuario}, 200

@sistema_de_atestados_blueprint.route('/editar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def editar_solicitacao_page():
    """
    Rota para a página de edição de solicitação de atestado.

    Returns:
        render_template: Template HTML da página de edição de solicitação.
    """

    try:

        hoje = date.today()

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)
            cadastro_terceirizado = dados.get('cadastro_terceirizado', False)

            if (
                str(dados["status"]).split("'")[1].split(" ")[0] != "Solicitado"
                and str(dados["status"]).split("'")[1].split(" ")[0] != "Devolvido"
            ):
                logging.error(f"A solicitação selecionada não pode ser editada.")
                flash("A solicitação selecionada não pode ser editada.", "error")
                return _redirect_template(cadastro_terceirizado)
                
            dados_editar = {}
            for chave, valor in dados.items():
                if chave == "data_inicio" or chave == "data_consulta":
                    dados_editar[chave] = datetime.strptime(valor[0], "%d/%m/%Y").strftime("%Y-%m-%d")
                
                elif chave == 'vinculos_id':
                    if valor and len(valor) == 1 and isinstance(valor[0], str) and valor[0].startswith('['):
                        try:
                            dados_editar[chave] = ast.literal_eval(valor[0])
                        except (ValueError, SyntaxError):
                            dados_editar[chave] = valor
                    else:
                        dados_editar[chave] = valor if valor else []
                        
                else:
                    dados_editar[chave] = valor[0] if valor else None

            data_justificativa = buscar_justificativas(int(dados_editar['solicitacao_id']))

            if data_justificativa["status"] == "error":
                logging.error(f"{data_justificativa['message']} - {data_justificativa['traceback']}")
                flash(data_justificativa["message"], data_justificativa["status"])
                return _redirect_template(cadastro_terceirizado)
                
            justificativas = data_justificativa.get("data")

            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()
                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')
                
                if justificativa["entidade"] == "Sistema":
                    data_formatada = date_obj.strftime('%d/%m/%Y')
                    
                else:
                
                    dia_ing = date_obj.strftime('%A')
                    mes_ing = date_obj.strftime('%B')
                    dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                    mes_pt = MESES.get(mes_ing, mes_ing)
                
                    dia_formatado = date_obj.strftime('%d')
                    ano_formatado = date_obj.strftime('%Y')
                    
                    data_formatada = f"{dia_pt}, {dia_formatado} de {mes_pt} de {ano_formatado}"
                    
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = f"{data_formatada} às {hora_formatada}"

            data = buscar_vinculos_usuario(session["usuario"]["servidor_id"] if not cadastro_terceirizado else dados_editar['servidor_id'])

            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return _redirect_template(cadastro_terceirizado)
                
            vinculos_usuario = data.get("data")

            for vinculo in vinculos_usuario:

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", vinculo.get("situacao_vinculo", "").lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = "temporario"
                else:
                    tipo = "efetivo/comissionado"

                vinculo["tipo_vinculo"] = tipo

            # Feriados nacionais e estaduais
            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")
            feriados = [data.strftime("%Y-%m-%d") for data in feriados_list]
            
            # Verifica se existe comprovante de parentesco
            cpf_servidor = session["servidor"]["cpf"]
            solicitacao_id = dados_editar["solicitacao_id"]
            
            res_verificacao = verificar_arquivos(cpf_servidor, solicitacao_id)

            tem_comprovante_parentesco = False
            if res_verificacao.status_code == 200:
                tem_comprovante_parentesco = res_verificacao.json().get("tem_comprovante_parentesco", False)

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=cpf_servidor,
                solicitacao_id=solicitacao_id,
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=cpf_servidor,
                solicitacao_id=solicitacao_id,
            )

            return render_template(
                "sistema_de_atestados/solicitacao/editar_solicitacao.html",
                dados_editar=dados_editar,
                justificativas=justificativas,
                hoje=hoje,
                vinculos_usuario=vinculos_usuario,
                feriados=feriados,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                tem_comprovante_parentesco=tem_comprovante_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            vinculos = request.form.getlist("vinculo[]")
            categoria_atestado = request.form.get("categoria")
            parentesco = request.form.get("parentesco")
            data_inicio = request.form.get("data_inicio")
            duracao_periodo = request.form.get("duracao_periodo")
            tipo_periodo = request.form.get("tipo_periodo")
            minutos = request.form.get("minutos", type=int, default=0) if tipo_periodo == "horas" else 0
            nome_profissional = request.form.get("nome_profissional")
            registro_profissional = request.form.get("registro_profissional")
            especialidade = request.form.get("especialidade")
            data_consulta = request.form.get("data_consulta")
            
            entrega_fora_do_prazo = request.form.get("entrega_fora_do_prazo")
            entrega_fora_do_prazo = True if entrega_fora_do_prazo == "True" else False
            
            info_chefia = buscar_chefia_unidade(vinculos[0])

            cadastro_terceirizado = request.form.get('cadastro_terceirizado', False)

            if info_chefia["status"] == "error":
                logging.error(f"{info_chefia['message']} - {info_chefia['traceback']}")
                flash(info_chefia["message"], info_chefia["status"])
                return _redirect_template(cadastro_terceirizado)
                
            # Define se a solicitação será enviada para análise da chefia da unidade ou para a unidade superior.
            if info_chefia["message"] == "O usuário é o chefe da unidade." or info_chefia["message"] == "Encaminhamento exceção detectado.":
                unidade_analise = info_chefia.get("mdl_unidade_superior")
            else:
                unidade_analise = info_chefia.get("mdl_unidade")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            justificativa_id = request.form.get("justificativa_editada_id")

            atestado_file = request.files.get("atestado_file")
            parentesco_file = request.files.get("parentesco_file")

            status_editar = editar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                vinculos,
                info_chefia["carga_horaria_vinculo"],
                categoria_atestado,
                parentesco,
                data_inicio,
                duracao_periodo,
                minutos,
                tipo_periodo,
                nome_profissional,
                registro_profissional,
                especialidade,
                data_consulta,
                unidade_analise,
                justificativa,
                justificativa_id,
                atestado_file,
                parentesco_file,
                session["servidor"]["cpf"],
                entrega_fora_do_prazo
            )

            if status_editar["status"] == "error":
                logging.error(f"{status_editar['message']} - {status_editar['traceback']}")
                flash(status_editar["message"], status_editar["status"])
                return _redirect_template(cadastro_terceirizado)

            flash("Solicitação editada com sucesso!", "success")

            return _redirect_template(cadastro_terceirizado)

    except Exception as e:
        flash("Erro na rota de edição de solicitacao.", "error")
        logging.error(f"Erro ao editar solicitacao: {str(e)}\n{traceback.format_exc()}")
        return _redirect_template(cadastro_terceirizado)

def _redirect_template(cadastro_terceirizado):
    """
    Função para verificar de acordo com a flag qual página renderizar
    """
    if cadastro_terceirizado:
        return redirect(
            url_for("sistema_de_atestados.solicitacoes_unidade_page", **request.args)
        )
    return redirect(
        url_for("sistema_de_atestados.solicitacao_page", **request.args)
    )

@sistema_de_atestados_blueprint.route("/atestado/<cpf>/<int:solicitacao_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_atestado(cpf, solicitacao_id):
    
    return visualizar_arquivo(cpf, solicitacao_id, "atestado.pdf")

@sistema_de_atestados_blueprint.route("/comprovante_de_parentesco/<cpf>/<int:solicitacao_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_comprovante_de_parentesco(cpf, solicitacao_id):

    return visualizar_arquivo(cpf, solicitacao_id, "comprovante_de_parentesco.pdf")

@sistema_de_atestados_blueprint.route("/visualizar_solicitacao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_solicitacao_modal():
    """
    Rota para o modal de visualização de solicitação de atestado.

    Returns:
        render_template: Template HTML do modal de visualização de solicitação.
    """

    try:

        dados = request.args.to_dict(flat=False)

        if not dados.get("solicitacao_id"):
            return (
                jsonify(
                    {"status": "error", "message": "ID da solicitação não fornecido."}
                ),
                400,
            )

        chaves_lista = {"vinculos", "vinculos_num", "situacao_vinculos"}
        
        dados_visualizar = {}
        for chave, valor in dados.items():
            if chave in chaves_lista:
                if valor and len(valor) == 1 and isinstance(valor[0], str) and valor[0].startswith('['):
                    try:
                        dados_visualizar[chave] = ast.literal_eval(valor[0])
                    except (ValueError, SyntaxError):
                        dados_visualizar[chave] = valor
                else:
                    dados_visualizar[chave] = valor if valor else []
            else:
                dados_visualizar[chave] = valor[0] if valor else None

        for index, v in enumerate(dados_visualizar["vinculos"]):
            
            situacao_vinculo_normalizado = (
                unicodedata.normalize(
                    "NFD", dados_visualizar["situacao_vinculos"][index].lower()
                )
                .encode("ascii", "ignore")
                .decode("utf-8")
            )
            
            if "temporario" in situacao_vinculo_normalizado:
                dados_visualizar["tipo_vinculo"] = "temporario"
                break
            
            else:
                dados_visualizar["tipo_vinculo"] = "efetivo/comissionado"
        
        data_justificativa = buscar_justificativas(
            int(dados_visualizar["solicitacao_id"])
        )

        if data_justificativa["status"] == "error":
            logging.error(
                f"{data_justificativa['message']} - {data_justificativa['traceback']}"
            )
            return (
                jsonify({"status": "error", "message": data_justificativa["message"]}),
                500,
            )

        justificativas = data_justificativa.get("data", [])

        # Locale do 'atualizado_em' das justificativas
        for justificativa in justificativas:

            justificativa["autor"] = justificativa["autor"].title()
                
            date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')
            
            if justificativa["entidade"] == "Sistema":
                data_formatada = date_obj.strftime('%d/%m/%Y')
                
            else:
            
                dia_ing = date_obj.strftime('%A')
                mes_ing = date_obj.strftime('%B')
                dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                mes_pt = MESES.get(mes_ing, mes_ing)
            
                dia_formatado = date_obj.strftime('%d')
                ano_formatado = date_obj.strftime('%Y')
                
                data_formatada = f"{dia_pt}, {dia_formatado} de {mes_pt} de {ano_formatado}"
                
            hora_formatada = date_obj.strftime('%H:%M')

            justificativa["atualizado_em"] = f"{data_formatada} às {hora_formatada}"

        # Arquivos de atestado e comprovante de parentesco
        url_atestado = url_for(
            "sistema_de_atestados.visualizar_atestado",
            cpf=dados_visualizar["cpf"],
            solicitacao_id=dados_visualizar["solicitacao_id"],
        )

        url_comprovante_de_parentesco = url_for(
            "sistema_de_atestados.visualizar_comprovante_de_parentesco",
            cpf=dados_visualizar["cpf"],
            solicitacao_id=dados_visualizar["solicitacao_id"],
        )

        return jsonify(
            {
                "status": "success",
                "dados_visualizar": dados_visualizar,
                "justificativas": justificativas,
                "url_atestado": url_atestado,
                "url_comprovante_de_parentesco": url_comprovante_de_parentesco,
            }
        )

    except Exception as e:
        logging.error(
            f"Erro ao processar modal de visualização: {str(e)}\n{traceback.format_exc()}"
        )
        return (
            jsonify(
                {"status": "error", "message": "Erro interno ao carregar os dados."}
            ),
            500,
        )

@sistema_de_atestados_blueprint.route('/deletar_solicitacao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário")
def deletar_solicitacao_page():
    """
    Rota para deletar solicitação não analisada.

    Returns:
        Deleta a solicitação e retorna para o render_template da tela de consulta de solicitações.
    """

    try:
        solicitacao_id = request.form.get("solicitacao_id")
        cadastro_terceirizado = request.form.get("cadastro_terceirizado", False)

        deletar_solicitacao(session["servidor"]["cpf"], solicitacao_id)

        return _redirect_template(cadastro_terceirizado)

    except Exception as e:
        flash("Erro na rota de exclusão de solicitação.", "error")
        logging.error(f"Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}")
        return _redirect_template(cadastro_terceirizado)

@sistema_de_atestados_blueprint.route("/solicitacao_analise", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def solicitacao_analise_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados submetidas para análise.

    Returns:
        render_template: Template HTML da página de solicitações para análise.
    """

    try:

        hoje = date.today()

        dados = buscar_solicitacao_analise(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))

@sistema_de_atestados_blueprint.route("/analisar_solicitacao", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def analisar_solicitacao_page():
    """
    Rota para a página de análise de solicitação de atestado.

    Returns:
        render_template: Template HTML da página de análise de solicitação.
    """

    try:

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)

            # formata data
            data_formatada = datetime.strptime(dados["data_inicio"][0], "%d/%m/%Y").strftime("%Y-%m-%d")
            
            meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
            
            dados["data_referencia"] = f"{meses[date.fromisoformat(data_formatada).month-1]}/{date.fromisoformat(data_formatada).year}"

            # Verifica limites de 18 atestados no a no e 3 atestados no mês para cadas vínculo na lista de vínculos
            lista_resultados_verificacao = []
            lista_tipos_vinculos = []
            dados["atestado_mesma_data"] = False
            for index, vinculo in enumerate(dados["vinculos_id"]):

                if verificar_mesma_data_inicio(dados["solicitacao_id"][0], vinculo, datetime.strptime(dados["data_inicio"][0], '%d/%m/%Y').strftime('%Y-%m-%d'))['resultado']:
                    dados["atestado_mesma_data"] = True

                lista_resultados_verificacao.append(verificar_limite_atestados(dados["solicitacao_id"][0], vinculo, data_formatada, dados["tempo_de_atestado"][0], dados["minutos"][0], dados["tipo_periodo"][0], dados["categoria"][0]))

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", dados["situacao_vinculos"][index].lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    lista_tipos_vinculos.append("temporario")
                else:
                    lista_tipos_vinculos.append("efetivo/comissionado")

            dados["limites_atestados"] = lista_resultados_verificacao
            dados["tipos_vinculos"] = lista_tipos_vinculos

            data_justificativa = buscar_justificativas(
                int(dados["solicitacao_id"][0])
            )

            if data_justificativa["status"] == "error":
                logging.error(f"{data_justificativa['message']} - {data_justificativa['traceback']}")
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(url_for("sistema_de_atestados.solicitacao_analise_page", **request.args))

            justificativas = data_justificativa.get("data")

            # Locale do 'atualizado_em' das justificativas
            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()
                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')
                
                if justificativa["entidade"] == "Sistema":
                    data_formatada = date_obj.strftime('%d/%m/%Y')
                    
                else:
                
                    dia_ing = date_obj.strftime('%A')
                    mes_ing = date_obj.strftime('%B')
                    dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                    mes_pt = MESES.get(mes_ing, mes_ing)
                
                    dia_formatado = date_obj.strftime('%d')
                    ano_formatado = date_obj.strftime('%Y')
                    
                    data_formatada = f"{dia_pt}, {dia_formatado} de {mes_pt} de {ano_formatado}"
                    
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = f"{data_formatada} às {hora_formatada}"

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao.html",
                dados_analisar=dados,
                justificativas=justificativas,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_analise_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            resultado_analise = request.form.get("resultado_analise")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            status_analisar = analisar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                resultado_analise,
                justificativa,
            )

            if status_analisar["status"] == "error":
                logging.error(f"{status_analisar['message']} - {status_analisar['traceback']}")
                flash(status_analisar["message"], status_analisar["status"])
                return redirect(url_for("sistema_de_atestados.solicitacao_analise_page", **request.args))

            return redirect(
                url_for("sistema_de_atestados.solicitacao_analise_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de análise de solicitacao.", "error")
        logging.error(f"Erro ao analisar solicitacao: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.solicitacao_analise_page", **request.args))

@sistema_de_atestados_blueprint.route("/solicitacao_analise_folha", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def solicitacao_analise_folha_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados submetidas para análise da folha.

    Returns:
        render_template: Template HTML da página de solicitações para análise da folha.
    """

    try:

        hoje = date.today()

        dados = buscar_solicitacao_analise(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise_folha.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))
        
@sistema_de_atestados_blueprint.route("/analisar_solicitacao_folha", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def analisar_solicitacao_folha_page():
    """
    Rota para a página de análise de solicitação de atestado pela folha.

    Returns:
        render_template: Template HTML da página de análise da folha.
    """

    try:

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)

            # formata data
            data_formatada = datetime.strptime(dados["data_inicio"][0], "%d/%m/%Y").strftime("%Y-%m-%d")
            
            meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
            
            dados["data_referencia"] = f"{meses[date.fromisoformat(data_formatada).month-1]}/{date.fromisoformat(data_formatada).year}"

            # Verifica limites de 18 atestados no a no e 3 atestados no mês para cadas vínculo na lista de vínculos
            lista_resultados_verificacao = []
            lista_tipos_vinculos = []
            dados["atestado_mesma_data"] = False
            for index, vinculo in enumerate(dados["vinculos_id"]):

                if verificar_mesma_data_inicio(dados["solicitacao_id"][0], vinculo, datetime.strptime(dados["data_inicio"][0], '%d/%m/%Y').strftime('%Y-%m-%d'))['resultado']:
                    dados["atestado_mesma_data"] = True

                lista_resultados_verificacao.append(verificar_limite_atestados(dados["solicitacao_id"][0], vinculo, data_formatada, dados["tempo_de_atestado"][0], dados["minutos"][0], dados["tipo_periodo"][0], dados["categoria"][0]))

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", dados["situacao_vinculos"][index].lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    lista_tipos_vinculos.append("temporario")
                else:
                    lista_tipos_vinculos.append("efetivo/comissionado")

            dados["limites_atestados"] = lista_resultados_verificacao
            dados["tipos_vinculos"] = lista_tipos_vinculos

            data_justificativa = buscar_justificativas(
                int(dados["solicitacao_id"][0])
            )

            if data_justificativa["status"] == "error":
                logging.error(
                    f"{data_justificativa['message']} - {data_justificativa['traceback']}"
                )
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_folha_page", **request.args
                    )
                )

            justificativas = data_justificativa.get("data")

            # Locale do 'atualizado_em' das justificativas
            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()
                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')
                
                if justificativa["entidade"] == "Sistema":
                    data_formatada = date_obj.strftime('%d/%m/%Y')
                    
                else:
                
                    dia_ing = date_obj.strftime('%A')
                    mes_ing = date_obj.strftime('%B')
                    dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                    mes_pt = MESES.get(mes_ing, mes_ing)
                
                    dia_formatado = date_obj.strftime('%d')
                    ano_formatado = date_obj.strftime('%Y')
                    
                    data_formatada = f"{dia_pt}, {dia_formatado} de {mes_pt} de {ano_formatado}"
                    
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = f"{data_formatada} às {hora_formatada}"

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao_folha.html",
                dados_analisar=dados,
                justificativas=justificativas,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_analise_folha_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            resultado_analise = request.form.get("resultado_analise")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            status_analisar = analisar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                resultado_analise,
                justificativa,
            )

            if status_analisar["status"] == "error":
                logging.error(
                    f"{status_analisar['message']} - {status_analisar['traceback']}"
                )
                flash(status_analisar["message"], status_analisar["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_folha_page", **request.args
                    )
                )

            return redirect(
                url_for("sistema_de_atestados.solicitacao_analise_folha_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de análise de solicitacao.", "error")
        logging.error(
            f"Erro ao analisar solicitacao: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.solicitacao_analise_folha_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/aguardando_lancamento_folha", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def aguardando_lancamento_folha_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados que estão aguardando lançamento no RHNet.

    Returns:
        render_template: Template HTML da página de solicitações aguardando lançamento no RHNet.
    """

    try:

        hoje = date.today()

        dados = buscar_aguardando_lancamento(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/lancar_rhnet.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))
    
@sistema_de_atestados_blueprint.route("/lancar_rhnet", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def lancar_rhnet():
    """
    Rota para lançar as solicitações no RHNet.
    """

    try:
        # Busca folha_referencia
        dados = buscar_referencia()
        
        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.aguardando_lancamento_folha_page", **request.args))
        
        folha_referencia = dados.get("folha_referencia")
        
        data = request.get_json().get('solicitacoes', [])
        
        num_sucessos = incluir_rhnet(data, folha_referencia)

        return jsonify({"status": "success", "message": f"{num_sucessos} de {len(data)} solicitação(ões) lançada(s) com sucesso!"})

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(f"Erro ao lançar no RHNet: {str(e)}\n{traceback.format_exc()}")

        return redirect(url_for("sistema_de_atestados.aguardando_lancamento_folha_page", **request.args))