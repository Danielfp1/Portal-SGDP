# 
# Imports
# 

# Imports padrões
import logging
import os
import traceback
from datetime import datetime
from sqlalchemy import or_
from app.config.db import db

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
# Novo: Import para tratamento de exceções do Selenium
from selenium.common.exceptions import TimeoutException, WebDriverException

# Imports locais
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.Cargo import Cargo
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_cadastro_de_processos.processos_sei_service import listar_processos_por_unidade_e_atribuicao
from app.services.sistema_de_cadastro_de_processos.criar_documento import inserir_documento_service
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.models.sistema_de_cadastro_de_processos.TemplateDocumento import TemplateDocumento
from app.services.sistema_de_consultas_de_pad.sistema_de_consultas_de_pad import consultar_sei

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_cadastro_de_processos_blueprint = Blueprint('sistema_de_cadastro_de_processos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_cadastro_de_processos_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial.
    Consulta ProcessosSEI filtrando pela unidade do servidor logado.
    """

    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    try:
        # Pega o ID do servidor da sessão (Isso sempre existe se estiver logado)
        servidor_id = session["servidor"]["id"]

        ids_permitidos_corset = [36006, 30469, 13522, 35844, 29984, 32523, 42446, 39733] # 42446 HUDSON, 39733 GABRIEL
        exibir_botao_corset = servidor_id in ids_permitidos_corset
        
        # Chama o serviço passando o ID
        resultado = listar_processos_por_unidade_e_atribuicao(
            servidor_id=servidor_id,
            page=page,
            per_page=15,
            search_query=query
        )

        if resultado.get("status") == "error":
            # Se der erro (ex: sem vinculo), avisa o usuário
            flash(resultado["message"], "error")
            processos_data = {"items": [], "pages": 0, "total": 0}
        else:
            processos_data = resultado["processos"]

    except Exception as e:
        flash("Erro ao acessar a página de processos.", "error")
        logging.error('Erro ao carregar home: ' + str(e) + '\n' + traceback.format_exc())
        processos_data = {"items": [], "pages": 0, "total": 0}
    
    return render_template("sistema_de_cadastro_de_processos/home/home.html", 
        processos=processos_data["items"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=processos_data["pages"],
        total=processos_data["total"],
        assuntos=[],
        exibir_botao_corset=exibir_botao_corset)


@sistema_de_cadastro_de_processos_blueprint.route("/criar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_processo():
    """
    Rota para criar um processo no banco.

    - / (POST) - Rota para criar um processo no banco.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
    """

    # Busca os dados da requisição
    data_autuacao = request.form.get("data_novo_processo")
    assunto_id = request.form.get("assunto_novo_processo")
    numero_processo = request.form.get("numero_novo_processo")
    cpf = request.form.get("cpf_novo_processo")
    vinculo_id = request.form.get("vinculo_novo_processo")
    servidor_externo = int(request.form.get("servidor_externo_novo_processo", 0))
    observacao = request.form.get("observacao_novo_processo")

    # Verifica se os dados foram informados
    if not data_autuacao or not assunto_id or not numero_processo:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/create_processo", json={"data_autuacao": data_autuacao, "assunto_id": assunto_id, "numero_processo": numero_processo, "cpf": cpf, "servidor_externo": servidor_externo, "observacao": observacao, "vinculo_id": vinculo_id})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", "Criou um processo no Sistema de Criação de processos.")

        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao criar processo.", "error")
        logging.error('Erro ao criar a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

@sistema_de_cadastro_de_processos_blueprint.route("/get_vinculos_by_cpf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_processo_buscar_vinculos():
    """
    Rota para buscar os vínculos de um servidor.
    Agora também busca o NOME no banco local para garantir a exibição.
    """

    # 1. Busca o CPF do JSON enviado pelo Javascript
    cpf = request.get_json().get("cpf")

    if not cpf:
        return {"status": "error", "message": "CPF não informado."}, 400

    try:
        # ---- BUSCA CPF NA API EXTERNA ----
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_vinculos_by_cpf",
            json={"cpf": cpf}
        )
        json_response = response.json()

        if json_response.get("status") == "error":
            return json_response, 500

        # ---- BUSCA NOME NO BANCO LOCAL ----

        servidor_encontrado = Servidor.query.filter(
            Servidor.cpf == cpf   # certifique-se que Servidor.cpf tem o mesmo formato
        ).first()

        nome_servidor_local = (
            servidor_encontrado.nome if servidor_encontrado else "NOME NÃO ENCONTRADO"
        )

        json_response["nome_servidor_local"] = nome_servidor_local

        return json_response, 200

    except Exception as e:
        return {
            "status": "error",
            "message": "Erro ao buscar os vínculos do servidor.",
            "traceback": str(e)
        }, 500



@sistema_de_cadastro_de_processos_blueprint.route("/marcar_processo_como_excluido", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_marcar_processo_como_excluido():
    """
    Rota para marcar um processo como excluído no banco.

    - / (POST) - Rota para marcar um processo como excluído no banco.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
    """

    # Busca os dados da requisição
    processo_id = request.form.get("processo_id_remocao")

    # Verifica se os dados foram informados
    if not processo_id:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/marcar_como_excluido", json={"processo_id": processo_id})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", f"Excluiu o processo {processo_id} no Sistema de Cadastro de Processos.")
        
        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao excluir processo.", "error")
        logging.error('Erro ao excluir a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))


@sistema_de_cadastro_de_processos_blueprint.route("/criar_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_documento():
    """
    Rota para criar o documento (Diligência ou Corset) no SEI.
    """
    # 1. Coleta dados básicos
    numero_processo = request.form.get("numero_processo_doc")
    id_unidade_processo = request.form.get("id_unidade_processo")
    cpf_raw = request.form.get("cpf_interessado_doc")
    vinculo_id = request.form.get("vinculo_interessado")
    tipo_documento = request.form.get("tipo_documento_selecao")
    tipo_certidao = request.form.get("tipo_corset_sub")
    
    # --- Captura de Textos Específicos ---
    texto_intro = None
    texto_status_list = [] # Agora é uma lista
    
    tipo_aposentadoria = request.form.get("tipo_aposentadoria")

    MAPA_APOSENTADORIA = {
        "texto_aposentadoria_voluntaria": "Voluntária",
        "texto_aposentadoria_invalidez": "Invalidez",
        "texto_aposentadoria_pcd": "PcD",
        "texto_aposentadoria_compulsoria": "Compulsória",
        "texto_aposentadoria_capacidade": "Capacidade"
    }
    if tipo_aposentadoria in MAPA_APOSENTADORIA:
        tipo_aposentadoria = MAPA_APOSENTADORIA[tipo_aposentadoria]

    if tipo_documento == "corset":
        # No Corset temos Intro + Lista de Situações
        texto_intro = request.form.get("texto_corset_intro")
        # Captura a lista de textos das situações
        texto_status_list = request.form.getlist("texto_situacao_corset[]")

    elif tipo_documento == "diligencia":
        # Na Diligência é apenas um
        texto_intro = request.form.get("texto_introdutorio_final")
        
    elif tipo_documento == "diligencia_corset":
        texto_intro = request.form.get("texto_corset_intro")

    # Nome do analista
    nome_analista = session["servidor"]["nome"]

    # Declarações (apenas para Diligência, mas coletamos igual)
    detalhes_declaracao = request.form.getlist("detalhe_declaracao[]")

    try:
        # 1. BUSCAR NOME DO SERVIDOR
        cpf_limpo = cpf_raw.replace(".", "").replace("-", "")
        nome_servidor = "NOME NÃO ENCONTRADO"
        
        servidor = Servidor.query.filter_by(cpf=cpf_limpo).first()
        if servidor:
            nome_servidor = servidor.nome
        else:
            if vinculo_id:
                vinc = Vinculo.query.get(vinculo_id)
                nome_servidor = vinc.servidor.nome if vinc and vinc.servidor else "NOME NÃO ENCONTRADO"

        # 2. BUSCAR A CRE
        nome_cre = "COORDENAÇÃO REGIONAL NÃO IDENTIFICADA"
        if vinculo_id:
            modulacao = Modulacao.query\
                .filter(Modulacao.vinculo_id == vinculo_id)\
                .filter(or_(Modulacao.data_fim.is_(None), Modulacao.data_fim > datetime.now().date()))\
                .order_by(Modulacao.data_inicio.desc())\
                .first()
            
            if modulacao and modulacao.unidade:
                if hasattr(modulacao.unidade, 'coordenacao_regional') and modulacao.unidade.coordenacao_regional:
                    nome_cre = modulacao.unidade.coordenacao_regional.nome
                elif hasattr(modulacao.unidade, 'regional') and modulacao.unidade.regional:
                    nome_cre = modulacao.unidade.regional.nome
                else:
                    nome_cre = modulacao.unidade.nome

        # 3. CHAMADA DO SERVIÇO
        # Juntamos a lista de status em um único texto (separado por quebras) para passar ao serviço
        # Ou passamos a lista se o serviço suportar. Vamos juntar aqui para simplificar.
        texto_status_final = ""
        if texto_status_list:
            texto_status_final = "<br>".join(texto_status_list)

        resultado = inserir_documento_service(
            id_unidade=id_unidade_processo,
            numero_processo=numero_processo,
            nome_servidor=nome_servidor,
            nome_cre=nome_cre,
            detalhes_declaracao=detalhes_declaracao,
            texto_intro=texto_intro,
            texto_status=texto_status_final, # Passando o texto concatenado
            nome_analista=nome_analista,
            tipo_documento=tipo_documento,
            tipo_certidao=tipo_certidao,
            tipo_aposentadoria=tipo_aposentadoria
        )

        if resultado['status'] == 'success':
            flash(f"Documento ({tipo_documento}) inserido com sucesso!", "success")
            registrar_log("info", f"Inseriu {tipo_documento} no processo {numero_processo}")
        else:
            flash(f"Erro ao inserir: {resultado.get('message')}", "error")

        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

    except Exception as e:
        logging.error(f"Erro ao criar documento: {traceback.format_exc()}")
        flash("Erro interno ao processar documento.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
    
@sistema_de_cadastro_de_processos_blueprint.route("/api/templates-declaracao", methods=["GET"])
@login_requerido()
def get_templates_declaracao():
    """
    API: Retorna todos os textos padrões salvos no banco de dados.
    Retorna um JSON: { "chave_do_banco": "texto_do_banco", ... }
    """
    try:
        templates = TemplateDocumento.query.all()
        
        # Converte a lista do banco para um dicionário {chave: texto}
        # Exemplo: {'diligencia_acumulacao_cargo': 'Texto...', 'diligencia_acumulacao_beneficio': 'Texto...'}
        resultado = {t.tipo: t.texto for t in templates}
        
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/api/templates-declaracao", methods=["POST"])
@login_requerido()
def save_template_declaracao():
    """
    API: Salva ou atualiza um texto padrão no banco de dados.
    A alteração afeta TODOS os usuários.
    """
    data = request.get_json()
    tipo = data.get("tipo")
    novo_texto = data.get("texto")

    if not tipo or not novo_texto:
        return jsonify({"status": "error", "message": "Dados inválidos"}), 400

    try:
        # Verifica se já existe um template para essa tipo
        template = TemplateDocumento.query.filter_by(tipo=tipo).first()

        if template:
            # Atualiza existente
            template.texto = novo_texto
        else:
            # Cria novo
            novo_template = TemplateDocumento(tipo=tipo, texto=novo_texto)
            db.session.add(novo_template)
        
        db.session.commit()
        return jsonify({"status": "success", "message": "Template atualizado para todos os usuários!"})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("/get_dados_vinculo_interessado", methods=["POST"])
@login_requerido()
def get_dados_vinculo_interessado():
    """
    Retorna dados do vínculo (cargo, lotação, CRE e CPF mascarado)
    com base na modulação ativa.
    """
    data = request.get_json()
    vinculo_id = data.get("vinculo_id")

    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado"}), 400

    try:
        # --- 1. Buscar vínculo ---
        vinculo = Vinculo.query.get(vinculo_id)
        if not vinculo:
            return jsonify({"status": "error", "message": "Vínculo não encontrado"}), 404

        # --- 2. Buscar modulação ativa mais recente ---
        modulacao = (
            Modulacao.query
            .filter(Modulacao.vinculo_id == vinculo_id)
            .filter(or_(
                Modulacao.data_fim.is_(None),
                Modulacao.data_fim > datetime.now().date()
            ))
            .order_by(Modulacao.data_inicio.desc())
            .first()
        )

        nome_cre = "COORDENAÇÃO REGIONAL NÃO IDENTIFICADA"
        lotacao = "LOTAÇÃO NÃO IDENTIFICADA"

        # --- 3. Obter lotação (Unidade.nome_folha) ---
        if modulacao and modulacao.unidade:
            # Aqui finalmente pegamos a lotação correta
            lotacao = modulacao.unidade.nome_folha or "LOTAÇÃO NÃO IDENTIFICADA"

            # CRE / Regional
            unidade = modulacao.unidade
            if hasattr(unidade, 'coordenacao_regional') and unidade.coordenacao_regional:
                nome_cre = unidade.coordenacao_regional.nome
            elif hasattr(unidade, 'regional') and unidade.regional:
                nome_cre = unidade.regional.nome
            else:
                nome_cre = unidade.nome

        # --- 4. Cargo (Vinculo → Cargo → descricao) ---
        cargo = vinculo.cargo.descricao if vinculo.cargo else "CARGO NÃO IDENTIFICADO"

        # --- 5. CPF Mascarado ---
        cpf_mascarado = "CPF NÃO IDENTIFICADO"
        if vinculo.servidor and vinculo.servidor.cpf:
            cpf_limpo = vinculo.servidor.cpf.replace(".", "").replace("-", "")
            if len(cpf_limpo) == 11:
                cpf_mascarado = f"***.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-**"
            else:
                cpf_mascarado = vinculo.servidor.cpf

        # --- 6. Retorno ---
        return jsonify({
            "status": "success",
            "nome_cre": nome_cre,
            "nome_servidor": vinculo.servidor.nome if vinculo.servidor else "",
            "cargo": cargo,
            "lotacao": lotacao,
            "cpf_mascarado": cpf_mascarado
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/api/consultar_pad_corset", methods=["POST"])
@login_requerido()
def api_consultar_pad_corset():
    """
    API para consultar PAD/CORSET via SEI e retornar o HTML dos resultados.
    """
    data = request.get_json()
    cpf_raw = data.get("cpf")

    # 1. Validação de CPF
    if not cpf_raw:
        return jsonify({"status": "error", "message": "CPF não informado."}), 400

    cpf_limpo = cpf_raw.replace(".", "").replace("-", "").strip()
    if not cpf_limpo.isdigit() or len(cpf_limpo) != 11:
        return jsonify({"status": "error", "message": "CPF inválido. Por favor, insira um CPF com 11 dígitos numéricos."}), 400

    try:
        # Formata o CPF para a busca, se necessário. O serviço `consultar_sei`
        # já deve lidar com a formatação interna ou esperar um formato específico.
        # Aqui, passamos o CPF formatado para consistência.
        cpf_formatado = formatar_cpf(cpf_limpo)
        
        # O serviço `consultar_sei` é responsável por iniciar o navegador,
        # realizar a consulta e fechar o navegador.
        # Quaisquer timeouts ou erros de WebDriver devem ser tratados dentro dele
        # ou propagados como exceções.
        resultados = consultar_sei(cpf_formatado)
        
        # O serviço retorna uma lista de dicts: {"unidade": ..., "html": ..., "numero_resultados": ...}
        # Vamos retornar isso para o front renderizar
        return jsonify({"status": "success", "resultados": resultados})

    except TimeoutException as e:
        logging.error(f"Erro de Timeout ao consultar PAD/CORSET para CPF {cpf_limpo}: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "A consulta ao SEI excedeu o tempo limite. Tente novamente mais tarde."}), 504
    except WebDriverException as e:
        logging.error(f"Erro do WebDriver ao consultar PAD/CORSET para CPF {cpf_limpo}: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Ocorreu um erro no navegador ao tentar consultar o SEI. Verifique a configuração do WebDriver ou tente novamente."}), 500
    except Exception as e:
        logging.error(f"Erro inesperado na consulta PAD/CORSET para CPF {cpf_limpo}: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Ocorreu um erro interno ao processar a consulta. Por favor, contate o suporte."}), 500
