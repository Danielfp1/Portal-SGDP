# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date
import datetime
import calendar
# Imports de terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_ferias_coletivas.sistema_de_ferias_coletivas import (
    buscar_ferias_coletivas,
    buscar_dados_por_vinculo_id,
    buscar_afastamentos_por_vinculo_id,
    gerar_txt_ferias_coletivas,
    validar_ferias,
    buscar_municipios_service,
    buscar_escolas_por_municipio,
    buscar_regionais,
    buscar_vinculos_por_cpf,
    retornar_ferias,
    buscar_servidores_sem_modulacao,
    buscar_dados_sem_mdl_por_vinculo_id,
    buscar_quantitativos_por_regional_service
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ferias_coletivas_blueprint = Blueprint('sistema_de_ferias_coletivas', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ferias_coletivas_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de férias coletivas.

    - /home (GET) - Rota para a página inicial do sistema de férias coletivas.

    Returns:
        render_template: Template HTML da página inicial do sistema de férias coletivas.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias Coletivas")

    # Registra o log de acesso ao sistema
    registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou o sistema de férias coletivas")

    # Renderiza a página
    return render_template("sistema_de_ferias_coletivas/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)

@sistema_de_ferias_coletivas_blueprint.route("/selecionar_escola", methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def selecionar_escola_page():
    """
    Rota para a página de seleção de escola.

    Returns:
        render_template: Template HTML da página de seleção de escola.
    """

    # Buscar função de requisição da API em serviços
    try:
        if request.method == 'GET':
            # Busca os dados da página
            data = buscar_municipios_service("REGIONAL", session['servidor']['id'])

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
            
            # Armazena os dados
            municipios = data.get("municipios")

            # Renderiza a página de seleção de escola
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_escola/selecionar_escola.html",
                municipios=municipios,
                regional_id=session['modulacao']['unidade']['coordenacao_regional_id'],
                voltar_href=url_for('sistema_de_ferias_coletivas.home_page')
            )
        

    except Exception as e:
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

@sistema_de_ferias_coletivas_blueprint.route("/consultar_ferias")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def consultar_ferias_page():
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """

    # Buscar função de requisição da API em serviços
    try:
        status = request.args.get('status', default="PENDENTE CRE", type=str)
        query = request.args.get('query', default=None, type=str)
        ano = request.args.get('ano', default=str(date.today().year), type=str)
        page = request.args.get('page', default=1, type=int)
        escola_id = request.args.get('escola_id', type=int)
        municipio_id = request.args.get('municipio_id', type=int)
        escola = request.args.get('escola', type=str)
        municipio = request.args.get('municipio', type=str)

        data = buscar_ferias_coletivas(page, query, status, escola_id, ano, tipo="regional")
    
        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_escola_page", **request.args))
        
        # Armazena os dados
        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)

        return render_template(
            "sistema_de_ferias_coletivas/selecionar_escola/consultar_ferias/consultar_ferias.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            escola_id=escola_id,
            ano=ano,
            status=status,
            municipio_id=municipio_id,
            escola=escola,
            municipio=municipio,
            voltar_href=url_for('sistema_de_ferias_coletivas.selecionar_escola_page', **request.args),
        )

    except Exception as e:
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

@sistema_de_ferias_coletivas_blueprint.route('/consultar_ferias/validar_ferias/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def validar_ferias_page(vinculo_id):
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """
    try:
        
        # Verifica qual metodo foi chamada
        if request.method == 'GET':
            
            voltar_href=request.args.get('voltar_href','consultar_ferias_page')
            ano = request.args.get("ano")
            
            # Busca os dados do servidor e os afastamentos
            dados = buscar_dados_por_vinculo_id(vinculo_id, ano, escola_id=request.args.get("escola_id"))

            # Verifica se a requisição foi bem sucedida
            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page", **request.args))
            
            # Busca os afastamentos do servidor
            afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id, ano)


            
            # Renderiza a página de validação de férias
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_escola/consultar_ferias/validar_ferias/validar_ferias.html",
                dados=dados,
                afastamentos=afastamentos,
                ano=ano,
                municipio_id=request.args.get("municipio_id"),
                municipio=request.args.get("municipio"),
                escola_id=request.args.get("escola_id"),
                escola=request.args.get("escola"),
                page=request.args.get("page"),
                voltar_href=url_for(
                    f"sistema_de_ferias_coletivas.{voltar_href}",
                    municipio_id=request.args.get("municipio_id"),
                    municipio=request.args.get("municipio"),
                    escola_id=request.args.get("escola_id"),
                    escola=request.args.get("escola"),
                ),
                funcao = voltar_href
            )


        # Busca a ação do formulário    
        action = request.form.get('action')
        ferias_id = request.form.get('ferias_id')
        ano = request.form.get('ano')
        voltar_href = request.form.get('voltar_href', 'consultar_ferias_page')
        
        # Verifica se a ação é de aprovar ou reprovar
        response = validar_ferias(vinculo_id, ano, action, ferias_id, session['usuario']['id'], "REGIONAL", request.form.get('justificativa_cre', default="O servidor foi aprovado na análise."))

        # Verifica se a requisição foi bem sucedida
        if response['status'] == 'error':
            logging.error(f"{response['message']} - {response['traceback']}")
            flash(response['message'], 'error')
            return redirect(url_for(voltar_href, **request.args,
                escola_id=request.form.get("escola_id"),
                municipio_id=request.form.get("municipio_id"),
                escola=request.form.get("escola"),
                municipio=request.form.get("municipio"),
                regional_id=request.form.get("regional_id"),
                regional=request.form.get("regional")
            ))
            
        
        # Exibe mensagem de sucesso
        flash(response['message'], 'success')

        # Registra o log da ação
        registrar_log("info", f"Usuário {session['servidor']['nome']} - {action} - férias coletivas - Vínculo ID: {vinculo_id}")

        # Redireciona para a página de consulta de férias
        return redirect(
                url_for(f"sistema_de_ferias_coletivas.{voltar_href}",
                municipio_id=request.form.get("municipio_id"),
                municipio=request.form.get("municipio"),
                escola_id=request.form.get("escola_id"),
                escola=request.form.get("escola"),
                regional_id=request.form.get("regional_id"),
                regional=request.form.get("regional")))
    
    except Exception as e:
        logging.error(f"Erro ao validar férias: {str(e)}")
        flash("Erro ao validar férias.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args,
                escola_id=request.form.get("escola_id"),
                municipio_id=request.form.get("municipio_id"),
                escola=request.form.get("escola"),
                municipio=request.form.get("municipio"),
                regional_id=request.form.get("regional_id"),
                regional=request.form.get("regional")))
    
@sistema_de_ferias_coletivas_blueprint.route('/buscar_escolas', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def buscar_escolas():
    """
    Rota para buscar as escolas de um município.

    Returns:
        json: Lista de escolas do município.
    """
    try:
        # Busca o ID do município da requisição
        dados = request.json
        municipio_id = dados['municipio_id']
        regional_id = dados.get('regional_id', session['modulacao']['unidade']['coordenacao_regional_id'])

        # Busca as escolas do município
        escolas = buscar_escolas_por_municipio(regional_id, municipio_id, session['servidor']['id'])

        # Devolve a resposta da requisição
        return escolas
    
    except Exception as e:
        logging.error(f"Erro ao buscar escolas: {str(e)}")
        return jsonify({"status": "error", "message": "Erro ao buscar escolas."})
    
@sistema_de_ferias_coletivas_blueprint.route("/selecionar_regional", methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def selecionar_regional_page():
    """
    Rota para a página de seleção de regional.

    Returns:
        render_template: Template HTML da página de seleção de regional.
    """

    # Buscar função de requisição da API em serviços
    try:
        if request.method == 'GET':
            # Busca os dados da página
            data = buscar_regionais()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
            
            # Armazena os dados
            regionais = data.get("regionais")

            # Renderiza a página de seleção de regional
            return render_template("sistema_de_ferias_coletivas/selecionar_regional/selecionar_regional.html",
                                   regionais=regionais,
                                   voltar_href=url_for('sistema_de_ferias_coletivas.home_page')
                                   )
        

    except Exception as e:
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route("/consultar_ferias_reanalise")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def consultar_ferias_reanalise_page():
    """
    Rota para a página de reanálise de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """

    # Buscar função de requisição da API em serviços
    try:
        # Busca os argumentos da página
        status = request.args.get('status', default="TODOS", type=str)
        query = request.args.get('query', default=None, type=str)
        page = request.args.get('page', default=1, type=int)
        regional_id = request.args.get('regional_id', type=int)
        regional = request.args.get('regional', type=str)
        ano = request.args.get('ano', default=str(date.today().year), type=str)

        if page==0:
            page = 1

        # Busca os servidores para listar na página
        data = buscar_ferias_coletivas(page, query, status, regional_id, ano, tipo="gefop")

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_regional_page", **request.args))
        
        # Armazena os dados
        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)

        return render_template(
            "sistema_de_ferias_coletivas/selecionar_regional/consultar_ferias/consultar_ferias.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            regional=regional,
            regional_id=regional_id,
            ano=ano,
            status=status,
            voltar_href=url_for('sistema_de_ferias_coletivas.selecionar_regional_page', **request.args),
        )

    except Exception as e:
        flash("Erro ao abrir página de consulta.", "error")
        logging.error('Erro ao abrir página de consulta de reanálise: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_regional_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/consultar_ferias/reanalisar_ferias/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def reanalisar_ferias_page(vinculo_id):
    """
    Rota para a página de reanálise de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """
    try:
        # Verifica qual metodo foi chamada
        if request.method == 'GET':
            
            ano = request.args.get("ano")
            
            # Busca os dados do servidor
            dados = buscar_dados_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page", **request.args))

            # Busca os afastamentos
            afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if afastamentos["status"] == "error":
                logging.error(f"{afastamentos['message']} - {afastamentos['traceback']}")
                flash(afastamentos["message"], afastamentos["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page", **request.args))
            
            # Renderiza a página de validação de férias
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_regional/consultar_ferias/reanalisar_ferias/reanalisar_ferias.html",
                dados=dados,
                afastamentos=afastamentos,
                regional_id=request.args.get("regional_id"),
                regional=request.args.get("regional"),
                ano=ano,
                voltar_href=url_for(
                    'sistema_de_ferias_coletivas.consultar_ferias_reanalise_page',                     
                    regional_id=request.args.get("regional_id"),
                    regional=request.args.get("regional")
                )
            )

        # Busca a ação do formulário    
        action = request.form.get('action')
        ferias_id = request.form.get('ferias_id')
        ano = request.form.get('ano')
        
        #ação de Aprovar ou Reprovar as férias do servidor
        response = validar_ferias(vinculo_id, ano, action, ferias_id, session['usuario']['id'], "GEFOP", request.form.get('justificativa_gefop', default="O servidor foi aprovado na análise."))

        # Verifica se a requisição foi bem sucedida
        if response['status'] == 'error':
            logging.error(f"{response['message']} - {response['traceback']}")
            flash(response['message'], 'error')
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page",ano=ano, regional=request.args.get("regional"),
                regional_id=request.args.get("regional_id"))
            )
        
        # Exibe mensagem de sucesso
        flash(response['message'], 'success')

        # Registra o log da ação
        registrar_log("info", f"Usuário {session['servidor']['nome']} - {action} - férias coletivas - Vínculo ID: {vinculo_id}")

        # Redireciona para a página de consulta de férias
        return redirect(
                url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page", 
                regional_id=request.form.get("regional_id"),
                regional=request.form.get("regional")),
        )

    except Exception as e:
        logging.error(f"Erro ao analisar servidor: {str(e)}")
        flash("Erro ao validar férias.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_reanalise_page", **request.args, ano=ano, regional=request.form.get("regional"), regional_id=request.form.get("regional_id")))
    
@sistema_de_ferias_coletivas_blueprint.route('/selecionar_criterios', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def selecionar_criterio_page():
    """
    Rota para a página de seleção de critério para a consulta de férias.

    Returns:
        render_template: Template HTML da página de seleção de critério.
    """
    try:
        if request.method == 'GET':
            # Busca os dados da página
            data = buscar_regionais(tipo="todos")

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

            # Armazena os dados
            regionais = data.get("regionais")

            # Renderiza a página de seleção de regional
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_criterios/selecionar_criterios.html",
                regionais=regionais,
                voltar_href=url_for('sistema_de_ferias_coletivas.home_page')
            )
        # Verifica qual botão foi acionado
        acao = request.form.get('form')
        
        if acao == 'servidor':
            # Obtém os dados do formulário
            vinculo_id = request.form.get('selectVinculo')
            ano = request.form.get("selectAno")

            # Redireciona para a página de consulta de férias
            return redirect(url_for("sistema_de_ferias_coletivas.ferias_vinculo_page", vinculo_id=vinculo_id, ano=ano))

    except Exception as e:
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

    
@sistema_de_ferias_coletivas_blueprint.route('/buscar_vinculos', methods=['POST'])
@login_requerido()
def buscar_vinculos():
    """
    Rota para buscar os vínculos de um servidor.

    Returns:
        json: Dados dos vínculos do servidor.
    """
    try:
        # Obtém o CPF do corpo da requisição
        data = request.get_json()
        cpf = data.get("cpf")

        # Valida o CPF
        if not cpf:
            return jsonify({"status": "error", "message": "CPF não informado."}), 400

        # Busca os vínculos do servidor
        vinculos = buscar_vinculos_por_cpf(cpf)

        # Retorna os vínculos encontrados
        return vinculos

    except Exception as e:
        logging.error('Erro ao buscar vínculos: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro ao buscar vínculos."})
    
@sistema_de_ferias_coletivas_blueprint.route('/buscar_municipios', methods=['POST'])
@login_requerido()
def buscar_municipios():
    """
    Rota para buscar os municípios de um servidor.

    Returns:
        json: Dados dos municípios do servidor.
    """
    try:
        # Obtém o ID do servidor do corpo da requisição
        data = request.get_json()
        regional_id = data.get("regional_id")

        # Busca os municípios do servidor
        municipios = buscar_municipios_service("GEFOP", regional_id)

        # Retorna os municípios encontrados
        return municipios

    except Exception as e:
        logging.error('Erro ao buscar municípios: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro ao buscar municípios."})
    
@sistema_de_ferias_coletivas_blueprint.route('/ferias_vinculo/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def ferias_vinculo_page(vinculo_id):
    """
    Rota para a página de férias coletivas de um vínculo específico.

    - /ferias_vinculo/<int:vinculo_id> (GET) - Rota para a página de férias coletivas de um vínculo específico.

    Returns:
        render_template: Template HTML da página de férias coletivas do vínculo.
    """
    try:
        # Verifica qual metodo foi chamada
        if request.method == 'GET':
            # Busca o ano da requisição
            ano = request.args.get("ano")

            # Busca os dados do servidor
            dados = buscar_dados_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_gefop_page", **request.args))

            # Busca os afastamentos
            afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if afastamentos["status"] == "error":
                logging.error(f"{afastamentos['message']} - {afastamentos['traceback']}")
                flash(afastamentos["message"], afastamentos["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_gefop_page", **request.args))
            
            # Renderiza a página de validação de férias
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_criterios/consulta_vinculo/consulta_vinculo.html",
                dados=dados,
                afastamentos=afastamentos,
                ano=ano,
                regional_id=request.args.get("regional_id"),
                regional=request.args.get("regional"),
                voltar_href=url_for('sistema_de_ferias_coletivas.selecionar_criterio_page', **request.args)
            )
        
        ano = request.form.get("ano")
        
        # Executa o serviço de retornar as férias
        response = retornar_ferias(vinculo_id, ano, session['usuario']['id'])

        # Verifica se a requisição foi bem sucedida
        if response['status'] == 'error':
            logging.error(f"{response['message']} - {response['traceback']}")
            flash(response['message'], 'error')
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page"))
        
        # Exibe mensagem de sucesso
        flash(response['message'], 'success')

        # Registra o log da ação
        registrar_log("info", f"Usuário {session['servidor']['nome']} - retornou - férias coletivas - Vínculo ID: {vinculo_id}")

        # Redireciona para a página de consulta de férias
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page"))

    except Exception as e:
        flash("Erro ao abrir página de férias do vínculo.", "error")
        logging.error('Erro ao abrir página de férias do vínculo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/consulta_ferias_escola', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def consulta_ferias_escola_page():
    """
    Rota para a página de férias coletivas de uma escola.

    Returns:
        render_template: Template HTML da página de férias coletivas de uma escola.
    """
    # Buscar função de requisição da API em serviços
    try:
        status = request.args.get('status', default="PENDENTE CRE", type=str)
        query = request.args.get('query', default=None, type=str)
        page = request.args.get('page', default=1, type=int)
        ano = request.args.get('ano', default=str(date.today().year), type=str)
        escola_id = request.args.get('escola_id', type=int)
        municipio_id = request.args.get('municipio_id', type=int)
        escola = request.args.get('escola', type=str)
        municipio = request.args.get('municipio', type=str)
        

        # Busca os daddos da página
        data = buscar_ferias_coletivas(page, query, status, escola_id, ano, tipo="regional")
    
        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))
        
        # Armazena os dados
        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)

        return render_template(
            "sistema_de_ferias_coletivas/selecionar_criterios/consulta_escola/consulta_escola.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            ano=ano,
            escola_id=escola_id,    
            status=status,
            municipio_id=municipio_id,
            escola=escola,
            municipio=municipio,
            voltar_href=url_for('sistema_de_ferias_coletivas.selecionar_criterio_page', **request.args),
        )

    except Exception as e:
        flash("Erro ao buscar as férias coletivas.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/ferias_coletivas/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def consulta_ferias_vinculo_page(vinculo_id):
    """
   Rota para visualizar férias coletivas de um servidor.

    Returns:
        render_template: Template HTML da página de férias coletivas de um servidor.
    """
    try:
        # Busca os dados do servidor
        dados = buscar_dados_por_vinculo_id(vinculo_id)
        
        # Verifica se a requisição foi bem sucedida
        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_gefop_page", **request.args))

        # Busca os afastamentos
        afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id)
        # Verifica se a requisição foi bem sucedida
        if afastamentos["status"] == "error":
            logging.error(f"{afastamentos['message']} - {afastamentos['traceback']}")
            flash(afastamentos["message"], afastamentos["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_gefop_page", **request.args))
        
        # Renderiza a página de validação de férias
        return render_template(
            "sistema_de_ferias_coletivas/selecionar_criterios/consulta_escola/visualizar_ferias/visualizar_ferias.html",
            dados=dados,
            afastamentos=afastamentos,
            regional_id=request.args.get("regional_id"),
            regional=request.args.get("regional"),
            voltar_href=url_for('sistema_de_ferias_coletivas.consulta_ferias_escola_page', **request.args)
        )

    except Exception as e:
        flash("Erro ao abrir página de férias do vínculo.", "error")
        logging.error('Erro ao abrir página de férias do vínculo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/retornar_ferias', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def retornar_ferias_route():
    """
    Rota para retornar férias coletivas de um servidor.
    """

    vinculo_id = request.form.get("inputVinculoIdFerias")

    # Executa o serviço de retornar as férias
    data = retornar_ferias(vinculo_id, session['usuario']['id'])

    # Verifica se a requisição foi bem sucedida
    if data["status"] == "error":
        logging.error(f"{data['message']} - {data['traceback']}")
        flash(data["message"], data["status"])
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))

    # Registra o log da ação
    registrar_log("info", f"Usuário {session['servidor']['nome']} - retornou - férias coletivas - Vínculo ID: {vinculo_id}")

    # Exibe mensagem de sucesso
    flash("Férias coletivas retornadas com sucesso.", "success")

    return redirect(url_for("sistema_de_ferias_coletivas.selecionar_criterio_page", **request.args))

@sistema_de_ferias_coletivas_blueprint.route('/sem_modulacao', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def sem_modulacao_page():
    """
    Rota para exibir vinculos sem modulação para análise.
    """
    try:
        voltar_href=request.args.get('voltar_href','selecionar_escola_page')
        
        status = request.args.get('status', default="PENDENTE CRE", type=str)
        query = request.args.get('query', default=None, type=str)
        page = request.args.get('page', default=1, type=int)
        ano = request.args.get('ano', default=str(date.today().year), type=str)
        regional_id = request.args.get('regional_id', type=int)
        
        # Busca os servidores sem modulação de acordo com a regional do usuário
        data = buscar_servidores_sem_modulacao(session['servidor']['id'], query, status, page, ano, tipo="regional", regional_id=regional_id)

        if(data["status"] == "error"):
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_escola_page", **request.args))

        # Armazena os dados
        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)
        regional = data.get('regional')

        return render_template(
            "sistema_de_ferias_coletivas/selecionar_escola/consultar_ferias/consultar_ferias_sem_mdl.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            regional=regional,
            regional_id=regional_id,
            ano=ano,
            status=status,
            voltar_href=url_for(f"sistema_de_ferias_coletivas.{voltar_href}"),
            retorno_href=voltar_href
        )

    except Exception as e:
        logging.error(f"Erro ao buscar vínculos sem modulação: {str(e)}")
        flash("Erro ao buscar vínculos sem modulação.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_escola_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/consultar_ferias/validar_ferias_sem_mdl/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def validar_ferias_sem_mdl_page(vinculo_id):
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de validação de férias coletivas p/ servidor sem mdl.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """
    try:
        # 1. Captura de argumentos para persistência (GET)
        args_data = request.args if request.method == 'GET' else request.form
        
        # Filtros e paginação que precisam persistir
        filtros_persistentes = {
            "regional": args_data.get("regional"),
            "regional_id": args_data.get("regional_id"),
            "page": args_data.get("page", 1),
            "query": args_data.get("query", ""),
            "ano": args_data.get("ano"),
            "status": args_data.get("status"), # Adicionado para manter o filtro de status
            "voltar_href": args_data.get('voltar_href') or request.form.get('voltar_href') 
        }

        if request.method == 'GET':
            ano = filtros_persistentes["ano"]
            
            # Busca os dados necessários
            dados = buscar_dados_sem_mdl_por_vinculo_id(vinculo_id, ano)
            afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id, ano)
            
            contexto_template = {k: v for k, v in filtros_persistentes.items() if k != 'voltar_href'}
            
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_escola/consultar_ferias/validar_ferias/validar_ferias_sem_mdl.html",
                dados=dados,
                afastamentos=afastamentos,
                voltar_href=url_for("sistema_de_ferias_coletivas.sem_modulacao_page", **filtros_persistentes),
                retorno_href=filtros_persistentes['voltar_href'],
                **contexto_template # Passa os filtros individualmente para o template
            )
        # 2. Processamento do formulário (POST)
        action = request.form.get('action')
        ferias_id = request.form.get('ferias_id')
        ano = request.form.get('ano')
        
        response = validar_ferias(
            vinculo_id, ano, action, ferias_id, 
            session['usuario']['id'], "REGIONAL", 
            request.form.get('justificativa_cre')
        )

        if response['status'] == 'error':
            logging.error(f"{response['message']} - {response['traceback']}")
            flash(response['message'], 'error')
            # Retorna mantendo os filtros em caso de erro
            return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_page", **filtros_persistentes))

        flash(response['message'], 'success')
        registrar_log("info", f"Usuário {session['servidor']['nome']} - {action} - férias coletivas - Vínculo ID: {vinculo_id}")

        # Redireciona de volta para a lista EXATAMENTE onde o usuário estava
        return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_page", **filtros_persistentes))
    
    except Exception as e:
        logging.error(f"Erro ao validar férias: {str(e)}")
        flash("Erro ao validar férias.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_page", **request.args))

@sistema_de_ferias_coletivas_blueprint.route('/sem_modulacao_reanalise', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def sem_modulacao_reanalise_page():
    """
    Rota para exibir vinculos sem modulação para reanálise.
    """
    try:
        status = request.args.get('status', default="TODOS", type=str)
        query = request.args.get('query', default=None, type=str)
        page = request.args.get('page', default=1, type=int)
        ano = request.args.get("ano", default=str(date.today().year), type=str)
        regional_id = request.args.get('regional_id', type=int,default=1)

        # Busca os servidores sem modulação de acordo com a regional do usuário
        data = buscar_servidores_sem_modulacao(session['servidor']['id'], query, status, page, ano, tipo = "gefop", regional_id=regional_id)

        if(data["status"] == "error"):
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.selecionar_regional_page", **request.args))

        # Armazena os dados
        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)

        return render_template(
            "sistema_de_ferias_coletivas/selecionar_regional/consultar_ferias/consultar_ferias_sem_mdl.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            ano=ano,
            regional_id=regional_id,
            status=status,
            voltar_href=url_for('sistema_de_ferias_coletivas.selecionar_regional_page', **request.args),
        )

    except Exception as e:
        logging.error(f"Erro ao buscar vínculos sem modulação: {str(e)}")
        flash("Erro ao buscar vínculos sem modulação.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.selecionar_regional_page", **request.args))
  

@sistema_de_ferias_coletivas_blueprint.route('/consultar_ferias/reanalisar_ferias_sem_mdl/<int:vinculo_id>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Usuário")
def reanalisar_ferias_sem_mdl_page(vinculo_id):
    """
    Rota para a página de validação de férias coletivas.

    - /validar_ferias (GET) - Rota para a página de reananálise de férias coletivas p/ servidor sem mdl.

    Returns:
        render_template: Template HTML da página de validação de férias coletivas.
    """
    try:
        # Verifica qual metodo foi chamada
        if request.method == 'GET':
            
            ano = request.args.get("ano",default=str(date.today().year), type=str)
            
            # Busca os dados do servidor e os afastamentos
            dados = buscar_dados_sem_mdl_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_reanalise_page", **request.args))
            
            # Busca os afastamentos do serivdor
            afastamentos = buscar_afastamentos_por_vinculo_id(vinculo_id, ano)
            
            # Verifica se a requisição foi bem sucedida
            if afastamentos["status"] == "error":
                logging.error(f"{afastamentos['message']} - {afastamentos['traceback']}")
                flash(afastamentos["message"], afastamentos["status"])
                return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_reanalise_page", **request.args))

            # Renderiza a página de validação de férias
            return render_template(
                "sistema_de_ferias_coletivas/selecionar_regional/consultar_ferias/reanalisar_ferias/reanalisar_ferias_sem_mdl.html",
                dados=dados,
                afastamentos=afastamentos,
                page=request.args.get("page"),
                voltar_href=url_for('sistema_de_ferias_coletivas.sem_modulacao_reanalise_page')
            )

        # Busca a ação do formulário    
        action = request.form.get('action')
        ferias_id = request.form.get('ferias_id')
        ano = date.today().year
        
        # Verifica se a ação é de aprovar ou reprovar
        response = validar_ferias(vinculo_id, ano, action, ferias_id, session['usuario']['id'], "GEFOP", request.form.get('justificativa_gefop',  default="O servidor foi aprovado na análise."))

        # Verifica se a requisição foi bem sucedida
        if response['status'] == 'error':
            logging.error(f"{response['message']} - {response['traceback']}")
            flash(response['message'], 'error')
            return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_reanalise_page"))

        # Exibe mensagem de sucesso
        flash(response['message'], 'success')

        # Registra o log da ação
        registrar_log("info", f"Usuário {session['servidor']['nome']} - {action} - férias coletivas - Vínculo ID: {vinculo_id}")

        # Redireciona para a página de consulta de férias
        return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_reanalise_page"))
    
    except Exception as e:
        logging.error(f"Erro ao validar férias: {str(e)}")
        flash("Erro ao validar férias.", "error")
        return redirect(url_for("sistema_de_ferias_coletivas.sem_modulacao_reanalise_page", **request.args))
    
@sistema_de_ferias_coletivas_blueprint.route('/relatorios', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Analista")
def relatorios_page():
    """
    Rota para acessar a página de relatórios do sistema de férias coletivas.
    """

    def formatar_milhar(valor):
        # Expõe os quantitativos formatados sem perder os valores numéricos originais.
        return f"{valor:,}".replace(",", ".")
    
    anos = [2025, 2026]
    ano_selecionado = request.args.get("ano", default=2026, type=int)

    # Busca os dados na API
    dados = buscar_quantitativos_por_regional_service(ano_selecionado)

    # Verifica se a requisição foi bem sucedida
    if( dados["status"] == "error"):
        logging.error(f"{dados['message']} - {dados['traceback']}")
        flash(dados["message"], dados["status"])
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))
    
    # Armazena os dados na variavel
    dados_grafico_1 = dados.get("data", [])
    linhas_relatorio = []

    regionais = dados_grafico_1.get("regionais", [])
    analisado = dados_grafico_1.get("analisado", [])
    reanalisado = dados_grafico_1.get("reanalisado", [])
    pendente_cre = dados_grafico_1.get("pendente_cre", [])
    total = dados_grafico_1.get("total", [])

    for i, regional in enumerate(regionais):
        linhas_relatorio.append({
            "regional": regional,
            "analisado": formatar_milhar(analisado[i]) if int(i) < len(analisado) else 0,
            "reanalisado": formatar_milhar(reanalisado[i]) if int(i) < len(reanalisado) else 0,
            "pendente_cre": formatar_milhar(pendente_cre[i]) if int(i) < len(pendente_cre) else 0,
            "total": formatar_milhar(total[i]) if int(i) < len(total) else 0,
        })

    resumo = {
        "total": formatar_milhar(sum(total)),
        "analisado": formatar_milhar(sum(analisado)),
        "reanalisado": formatar_milhar(sum(reanalisado)),
        "pendente_cre": formatar_milhar(sum(pendente_cre)),
    }

    return render_template(
        "sistema_de_ferias_coletivas/relatorios/selecionar_relatorios.html",
        dados_grafico_1=dados_grafico_1,
        linhas_relatorio=linhas_relatorio,
        resumo=resumo,
        anos=anos,
        ano_selecionado=ano_selecionado,
        voltar_href=url_for('sistema_de_ferias_coletivas.home_page')
    )

@sistema_de_ferias_coletivas_blueprint.route('/relatorios/gerar_txt', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias Coletivas", descricao_nivel_minimo="Analista")
def gerar_relatorio_txt_page():
    """
    Gera um arquivo TXT com o resumo do relatório por coordenação regional.
    """
    ano_selecionado = request.args.get("ano", default=2026, type=int)

    relatorio = gerar_txt_ferias_coletivas("52026", ano_selecionado)
    
    resposta = make_response("".join(relatorio))
    resposta.headers["Content-Type"] = "text/plain; charset=utf-8"
    resposta.headers["Content-Disposition"] = f'attachment; filename="relatorio_ferias_coletivas_{ano_selecionado}.txt"'
    return resposta
