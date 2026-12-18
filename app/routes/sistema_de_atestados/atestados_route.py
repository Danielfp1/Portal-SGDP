# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime
from email.utils import parsedate_to_datetime
import unicodedata
from holidays import Brazil
import ast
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
import json
from flask import flash, jsonify, redirect, request, url_for, render_template, session, send_file

# Imports locais
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.atestados_service import (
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
    retornar_para_folha,
    buscar_aguardando_lancamento,
    verificar_arquivos,
    visualizar_arquivo,
    encaminhar_email_solicitacao,
    buscar_referencia,
    verificar_mesma_data_inicio,
    exportar_solicitacoes_excel,
    buscar_servidores_cadastro_terceiro_autorizado
)
from app.services.sistema_de_atestados.bots.lancar_rhnet import incluir_rhnet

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
            return redirect(url_for("home_page.home"))

        vinculos_usuario = data.get("data")
            
        # Busca solicitações do usuário
        dados = buscar_solicitacao(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("home_page.home"))

        todas_solicitacoes = dados.get("data", [])
        todas_solicitacoes = _anexar_urls_arquivos_obsoletos(dados.get("data", []))
        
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
        )

    except Exception as e:
        flash('Erro ao buscar solicitações de atestado.', 'error')
        logging.error(f'Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('home_page.home'))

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
        mdl = request.args.get("mdl", session["modulacao"]["unidade"]["mdl"])

        # Busca as unidades de acordo com o nivel do usuário
        response = buscar_unidades(session['servidor']['id'], nivel_acesso, session["modulacao"]["unidade"]["mdl"], rota="consulta_solicitacoes_unidade")

        if response["status"] == "error":
            flash(response["message"], response["status"])
            return redirect(url_for("home_page.home"))

        unidades = response["unidades"]

        # Busca solicitações do usuário
        dados = buscar_solicitacao(mdl=mdl)

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("home_page.home"))

        todas_solicitacoes = dados.get("data", [])
        todas_solicitacoes = _anexar_urls_arquivos_obsoletos(dados.get("data", []))

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacoes_unidade.html",
            hoje=hoje,
            solicitacoes=todas_solicitacoes,
            unidade_atual=int(mdl),
            unidades=unidades,
            nivel_acesso=nivel_acesso
        )

    except Exception as e:
        flash("Erro ao buscar solicitações de atestado.", "error")
        logging.error(f"Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("home_page.home"))

def _para_date(valor) -> date | None:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        try:
            # Converte o formato da session do Flask: 'Tue, 19 May 2026 00:00:00 GMT'
            return parsedate_to_datetime(valor).date()
        except (TypeError, ValueError):
            # Fallback caso venha em formato ISO: '2026-05-19'
            return datetime.fromisoformat(valor).date()
    return None

@sistema_de_atestados_blueprint.route("/solicitacoes_unidade/exportar", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def solicitacoes_unidade_export():
    try:
        mdl = request.args.get("mdl", None)
        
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

                elif chave == 'justificativas':
                    dados_editar[chave] = json.loads(valor[0])

                else:
                    dados_editar[chave] = valor[0] if valor else None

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
            cpf_servidor = dados_editar.get("cpf") or session["servidor"]["cpf"]
            solicitacao_id = dados_editar["solicitacao_id"]
            
            # Verifica se existe comprovante de parentesco
            res_verificacao = verificar_arquivos(cpf_servidor, solicitacao_id)
            tem_comprovante_parentesco = (
                res_verificacao.json().get("tem_comprovante_parentesco", False)
                if hasattr(res_verificacao, "status_code") and res_verificacao.status_code == 200
                else False
            )

            # Busca arquivos obsoletos com URLs montadas
            arquivos_obsoletos = _buscar_arquivos_obsoletos_portal(cpf_servidor, solicitacao_id)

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
                hoje=hoje,
                vinculos_usuario=vinculos_usuario,
                feriados=feriados,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                tem_comprovante_parentesco=tem_comprovante_parentesco,
                arquivos_obsoletos=arquivos_obsoletos,
                voltar_href=url_for(
                    "sistema_de_atestados.solicitacao_page"
                    if not cadastro_terceirizado
                    else "sistema_de_atestados.solicitacoes_unidade_page"
                ),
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

@sistema_de_atestados_blueprint.route("/arquivo_obsoleto/<cpf>/<int:solicitacao_id>/<nome_arquivo>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_arquivo_obsoleto(cpf, solicitacao_id, nome_arquivo):
    if not (nome_arquivo.startswith("atestado_obsoleto_") or nome_arquivo.startswith("comprovante_de_parentesco_obsoleto_")) or not nome_arquivo.endswith(".pdf"):
        return "Arquivo inválido.", 400

    return visualizar_arquivo(cpf, solicitacao_id, nome_arquivo)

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
            return redirect(url_for("home_page.home"))

        linhas_solicitacoes = dados.get("data")
        linhas_solicitacoes = _anexar_urls_arquivos_obsoletos(dados.get("data", []))

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("home_page.home"))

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
            dados["justificativas"] = json.loads(dados["justificativas"][0])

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

            arquivos_obsoletos = _buscar_arquivos_obsoletos_portal(
                dados["cpf"][0],
                dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao.html",
                dados_analisar=dados,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                arquivos_obsoletos=arquivos_obsoletos,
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
            return redirect(url_for("home_page.home"))

        linhas_solicitacoes = dados.get("data")
        linhas_solicitacoes = _anexar_urls_arquivos_obsoletos(dados.get("data", []))

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise_folha.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("home_page.home"))
        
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
            dados["justificativas"] = json.loads(dados["justificativas"][0])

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

            arquivos_obsoletos = _buscar_arquivos_obsoletos_portal(
                dados["cpf"][0],
                dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao_folha.html",
                dados_analisar=dados,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                arquivos_obsoletos=arquivos_obsoletos,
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

@sistema_de_atestados_blueprint.route("/retornar_para_folha", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def retornar_para_folha_page():
    """
    Rota para retornar uma solicitação da tela de lançamento no RHNet
    para a etapa de análise da folha (status = 'Folha').
    """
    try:
        dados = request.get_json() or {}
        solicitacao_id = dados.get("solicitacao_id")

        if not solicitacao_id:
            return jsonify({"status": "error", "message": "ID da solicitação não informado."}), 400

        resultado = retornar_para_folha(session["usuario"]["servidor_id"], solicitacao_id)

        if resultado["status"] == "error":
            logging.error(f"{resultado['message']} - {resultado.get('traceback')}")
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception as e:
        logging.error(f"Erro ao retornar solicitação para folha: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro interno ao retornar solicitação para a folha."}), 500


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
            return redirect(url_for("home_page.home"))

        linhas_solicitacoes = dados.get("data")
        linhas_solicitacoes = _anexar_urls_arquivos_obsoletos(dados.get("data", []))

        return render_template(
            "sistema_de_atestados/solicitacao/lancar_rhnet.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("home_page.home"))
    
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

def _anexar_urls_arquivos_obsoletos(solicitacoes):
    for s in solicitacoes:
        arquivos = s.get("arquivos_obsoletos") or []
        for arq in arquivos:
            arq["url"] = url_for(
                "sistema_de_atestados.visualizar_arquivo_obsoleto",
                cpf=s["cpf"],
                solicitacao_id=s["id"],
                nome_arquivo=arq["nome"],
            )
    return solicitacoes

def _buscar_arquivos_obsoletos_portal(cpf, solicitacao_id):
    res_verificacao = verificar_arquivos(cpf, solicitacao_id)
    arquivos_obsoletos = []

    if hasattr(res_verificacao, "status_code") and res_verificacao.status_code == 200:
        dados_arquivos = res_verificacao.json()
        for arq in dados_arquivos.get("arquivos_obsoletos", []):
            arquivos_obsoletos.append({
                **arq,
                "url": url_for(
                    "sistema_de_atestados.visualizar_arquivo_obsoleto",
                    cpf=cpf,
                    solicitacao_id=solicitacao_id,
                    nome_arquivo=arq["nome"],
                ),
            })

    return arquivos_obsoletos