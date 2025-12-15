# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify
from werkzeug.exceptions import NotFound
from sqlalchemy.orm import selectinload
from sqlalchemy import and_

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.services.sistema_de_inclusao.sei_gerar_processo_via_API import criar_processo_com_oficio
from app.config.db import db
from app.services.sistema_de_inclusao.sistema_de_inclusao import buscar_dados_pessoais

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_inclusao_blueprint = Blueprint('sistema_de_inclusao', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_inclusao_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de inclusão.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Inclusão")

    # Renderiza a página
    return render_template("sistema_de_inclusao/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)


@sistema_de_inclusao_blueprint.route("/inclusao_cre", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_cre_page():
    """
    Rota para a página de criar solicitações de inclusão no sistema de inclusão.
    """

    # Dados de desenvolvimento
    from app.models.base.Municipio import Municipio
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.sistema_de_inclusao.Inclusao import Inclusao

    # Busca os dados
    unidades = Unidade.query
    municipios = Municipio.query.all()
    
    # Serializa os dados para enviar pela rede
    municipios_serializable = [{
        **municipio.to_dict(),
        "regioes": [regiao.to_dict() for regiao in municipio.regioes]
    } for municipio in municipios]

    if session["modulacao"]["unidade"]["coordenacao_regional"]["nome"] != "CENTRALIZADA":
        municipios = municipios.filter(Municipio.coordenacao_regional_id == session["modulacao"]["unidade"]["coordenacao_regional_id"])
        unidades = unidades.filter(Unidade.municipio_id == session["modulacao"]["unidade"]["municipio_id"])
    funcoes = Funcao.query
    cargos = Cargo.query.join(QuantitativoCargo, QuantitativoCargo.cargo_id == Cargo.id)\
        .filter(QuantitativoCargo.qtd > 0)

    inclusoes = Inclusao.query.filter(Inclusao.status.in_(["Análise pendente", "Deferido pela GEMOS"])).all()

    inclusoes_serializable = [{
        **inclusao.to_dict(),
        "unidade": {**inclusao.unidade.to_dict(), "municipio": inclusao.unidade.municipio.to_dict(), "coordenacao_regional": inclusao.unidade.coordenacao_regional.to_dict()} if inclusao.unidade else None,
        "funcao": inclusao.funcao.to_dict() if inclusao.funcao else None,
        "cargo": inclusao.cargo.to_dict() if inclusao.cargo else None,
    } for inclusao in inclusoes]

    serialized_data = {
        "municipios": municipios_serializable,
        "unidades": [unidade.to_dict() for unidade in unidades],
        "funcoes": [funcao.to_dict() for funcao in funcoes],
        "cargos": [cargo.to_dict() for cargo in cargos],
        "inclusoes": inclusoes_serializable,
    }

    # Renderiza a página
    return render_template("sistema_de_inclusao/criar_inclusao_cre/criar_inclusao_cre.html", data=serialized_data, base_url=os.getenv)


@sistema_de_inclusao_blueprint.route("/criar_inclusao_cre_page_nova_inclusao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_cre_page_nova_inclusao():
    """
    Rota para incluir nova inclusão no sistema de inclusão.
    """

    # Busca os dados da requisição
    municipio = request.form.get("nova-inclusao-municipio")
    unidade = request.form.get("nova-inclusao-unidade")
    funcao_id = request.form.get("nova-inclusao-funcao")
    disciplina = request.form.get("nova-inclusao-disciplina")
    observacoes = request.form.get("nova-inclusao-observacoes")
    tipo_inclusao = request.form.get("nova-inclusao-tipo")
    cargo_id = request.form.get("nova-inclusao-cargo")

    # Verifica se os campos obrigatórios estão preenchidos
    if not tipo_inclusao or not municipio or not unidade or not funcao_id or not cargo_id:
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))
    
    # Verifica se foi selecionada uma disciplina para a função de professor
    if disciplina == "36" and not disciplina:
        flash("Preencha o campo 'Disciplina' quando a função for 'Outros'.", "error")
        return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))

    # Dados de desenvolvimento
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.base.Cargo import Cargo
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade
    from app.models.base.Servidor import Servidor
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Modulacao import Modulacao
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
        
    try:
        # cria o processo no SEI
        try:
            nome_usuario = session['servidor']['nome']
            funcao_usuario_id = session['modulacao']['funcao_id']

            unidade_obj = Unidade.query.get(unidade)
            funcao_obj = Funcao.query.get(funcao_id)
            cargo_obj = Cargo.query.get(cargo_id)
            funcao_usuario_obj = Funcao.query.get(funcao_usuario_id)
            
            # busca o nome e o coordenador da CRE
            coordenador_nome = ""
            cre_nome = ""
            cre_info = (
                db.session.query(CoordenacaoRegional.nome, Servidor.nome)
                .join(Unidade, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)
                .join(Modulacao, Modulacao.unidade_id == Unidade.id)
                .join(Vinculo, Vinculo.id == Modulacao.vinculo_id)
                .join(Servidor, Servidor.id == Vinculo.servidor_id)
                .filter(
                    Unidade.mdl == unidade_obj.unidade_superior,  # acha a CRE pelo mdl
                    Modulacao.funcao_id == 581
                )
                .first()
            )
            cre_nome = cre_info[0] if cre_info else ""
            coordenador_nome = cre_info[1] if cre_info else ""

            # monta o dicionário com os dados para substituir os placeholders no ofício
            inclusao_data = {
                "unidade": unidade_obj.nome_folha if unidade_obj else "",
                "funcao": funcao_obj.descricao if funcao_obj else "",
                "cargo": cargo_obj.descricao if cargo_obj else "",
                "disciplina": disciplina or "",
                "obs": observacoes or "",
                "nome_usuario": nome_usuario,
                "funcao_usuario": funcao_usuario_obj.descricao if funcao_usuario_obj else "",
                "nome_CRE": cre_nome,
                "coordenador_CRE": coordenador_nome
            }
            resp = criar_processo_com_oficio(15916, 588, 0, inclusao_data)
            numero_processo = resp["data"]["ProcedimentoFormatado"]

        except Exception as e:
            logging.error(f"Erro ao criar processo no SEI: {e}")
            flash("Erro ao criar processo no SEI! Inclusão não realizada.", "error")
            # sai da função para não tentar salvar a inclusão se der pobrema
            return  redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))

        # salva a inclusão no banco
        try:
            inclusao = Inclusao(
                unidade_id=unidade,
                funcao_id=funcao_id,
                cargo_id=cargo_id,
                disciplina=disciplina,
                observacao_cre=observacoes,
                tipo_inclusao=tipo_inclusao,
                status="Análise pendente",
                numero_processo=numero_processo
            )
            inclusao.save()
            flash(f"Inclusão criada com sucesso! Processo: {numero_processo}", "success")

        except Exception as e:
            logging.error(f"Erro ao salvar inclusão no banco: {e}")
            flash("Processo criado no SEI, mas ocorreu erro ao salvar a inclusão no sistema!", "warning")

    except Exception as e:
        logging.critical(f"Erro inesperado: {e}")
        flash("Erro inesperado ao processar a solicitação.", "error")

    return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))

@sistema_de_inclusao_blueprint.route("/criar_inclusao_dados_cadastrais_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_dados_cadastrais_page():
    """
    Rota para a página de dados cadastrais de uma inclusão.
    """
    
    # Renderiza a página
    return render_template("sistema_de_inclusao/criar_inclusao_cre/dados_cadastrais/dados_cadastrais.html", base_url=os.getenv("BASE_URL"))

    

@sistema_de_inclusao_blueprint.route("/criar_inclusao_buscar_dados_pessoais", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_buscar_dados_pessoais():
    """
    Rota para buscar os dados pessoais de uma inclusão.
    """
    # Busca o CPF da pessoa
    cpf = request.json.get("cpf")

    # Busca os dados
    dados = buscar_dados_pessoais(cpf)

    return dados

@sistema_de_inclusao_blueprint.route("/criar_inclusao_cre_page_incluir_documentos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_cre_page_incluir_documentos():
    """
    Rota para incluir os dados pessoais e os documentos no SEI.
    """

    # Busca os dados da requisição

    # Verifica se os campos obrigatórios estão preenchidos
    if False:
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))

    # Dados de desenvolvimento
    try:

        pass

    except Exception as e:
        logging.info(f"Erro ao incluir documentos: {e}")
        flash("Erro ao incluir documentos.", "error")

    return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))


@sistema_de_inclusao_blueprint.route("/criar_inclusao_cre_excluir_inclusao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_cre_excluir_inclusao():
    """
    Rota para excluir uma inclusão pendente de análise.
    """

    # Busca o ID da inclusão a ser excluída
    id_inclusao = request.args.get("id")

    # Dados de desenvolvimento
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    
    try:
        # Busca a inclusão pelo ID e exclui
        inclusao = Inclusao.query.get(id_inclusao)
        inclusao.delete()
        flash("Inclusão excluída com sucesso!", "success")
    except Exception as e:
        logging.info(f"Erro ao excluir inclusão: {e}")
        flash("Erro ao excluir inclusão.", "error")

    # Redireciona de volta para a página de criação de inclusão
    return redirect(url_for("sistema_de_inclusao.criar_inclusao_cre_page", **request.args))

@sistema_de_inclusao_blueprint.route("/analise_gemos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def analise_gemos_page():
    """
    Rota para a página de análise de solicitações de inclusão no sistema de inclusão.
    """

    # Dados de desenvolvimento
    from app.models.sistema_de_inclusao.Inclusao import Inclusao

    try:

        # Cria uma inclusão
        inclusoes = Inclusao.query.filter(Inclusao.status == "Análise pendente")\
            .order_by(Inclusao.criado_em.desc()).all()
        
        inclusoes_serializable = [{
            **inclusao.to_dict(),
            "unidade": {**inclusao.unidade.to_dict(), "municipio": inclusao.unidade.municipio.to_dict(), "coordenacao_regional": inclusao.unidade.coordenacao_regional.to_dict()} if inclusao.unidade else None,
            "funcao": inclusao.funcao.to_dict() if inclusao.funcao else None,
            "cargo": inclusao.cargo.to_dict() if inclusao.cargo else None,
        } for inclusao in inclusoes]

    except Exception as e:
        logging.info(f"Erro ao buscar inclusões: {e}")
        flash("Erro ao buscar inclusões.", "error")
        inclusoes_serializable = []

    # Renderiza a página
    return render_template("sistema_de_inclusao/analise_gemos/analise_gemos.html", voltar_href=url_for('sistema_de_inclusao.home_page'), inclusoes=inclusoes_serializable)


@sistema_de_inclusao_blueprint.route("/analise_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def analise_gemos_page_analisar_inclusao():
    """
    Rota para a requisição de análise da GEMOS.
    """

    # Busca os dados da requisição
    id_inclusao = request.form.get("id")
    status = request.form.get("status-solicitacao")
    observacao = request.form.get("observacao-analista")

    # Verifica se os campos obrigatórios estão preenchidos
    if not id_inclusao or not status:
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("sistema_de_inclusao.analise_gemos_page", **request.args))
    
    if status == "Indeferido" and not observacao:
        flash("Preencha o campo 'Observação' quando o status for 'Indeferido'.", "error")
        return redirect(url_for("sistema_de_inclusao.analise_gemos_page", **request.args))

    # Dados de desenvolvimento
    from app.models.sistema_de_inclusao.Inclusao import Inclusao

    try:

        inclusao = Inclusao.query.filter(Inclusao.id == id_inclusao).first()
        inclusao.status = status
        inclusao.observacao_gemos = observacao
        inclusao.save()

    except Exception as e:
        logging.info(f"Erro ao analisar inclusão: {e}")
        flash("Erro ao analisar inclusão.", "error")
        return redirect(url_for("sistema_de_inclusao.analise_gemos_page", **request.args))

    # Renderiza a página
    flash("Inclusão analisada com sucesso!", "success")
    return render_template("sistema_de_inclusao/analise_gemos/analise_gemos.html", voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/inclusao_sucot", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_sucot_page():
    """
    Rota para a inclusão de solicitações pela SUCOT.
    """

    # Dados de desenvolvimento
    from app.models.base.Municipio import Municipio
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.sistema_de_inclusao.Inclusao import Inclusao

    # Busca os dados
    unidades = Unidade.query
    municipios = Municipio.query.all()
    
    # Serializa os dados para enviar pela rede
    inclusoes = Inclusao.query.filter(Inclusao.status.in_(["Inclusão pendente"])).all()

    inclusoes_serializable = [{
        **inclusao.to_dict(),
        "unidade": {**inclusao.unidade.to_dict(), "municipio": inclusao.unidade.municipio.to_dict(), "coordenacao_regional": inclusao.unidade.coordenacao_regional.to_dict()} if inclusao.unidade else None,
        "funcao": inclusao.funcao.to_dict() if inclusao.funcao else None,
        "cargo": inclusao.cargo.to_dict() if inclusao.cargo else None,
    } for inclusao in inclusoes]

    serialized_data = {
        "inclusoes": inclusoes_serializable,
    }

    # Renderiza a página
    return render_template("sistema_de_inclusao/criar_inclusao_sucot/criar_inclusao_sucot.html", data=serialized_data,voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/inclusao_sucot", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def criar_inclusao_sucot_page_nova_inclusao():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Renderiza a página
    return render_template("sistema_de_inclusao/criar_inclusao_sucot/criar_inclusao_sucot.html", voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/rescisao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def rescisao_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Renderiza a página
    return render_template("sistema_de_inclusao/rescisao/rescisao.html", voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/rescisao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def rescisao_page_rescindir():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Renderiza a página
    return render_template("sistema_de_inclusao/rescisao/rescisao.html", voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/consultar_vagas", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def consultar_vagas_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Renderiza a página
    return render_template("sistema_de_inclusao/consultar_vagas/consultar_vagas.html", voltar_href=url_for('sistema_de_inclusao.home_page'))


@sistema_de_inclusao_blueprint.route("/alterar_vagas", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def alterar_vagas_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """
    
    # Busca os dados da página
    page = request.args.get("page", 1, int)
    query = request.args.get("query")

    # Dados de desenvolvimento
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.base.Cargo import Cargo
    from sqlalchemy import or_
    quantitativos = QuantitativoCargo.query\
        .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
        .order_by(QuantitativoCargo.cargo_id)
    
    # Filtra de acordo com a query do usuário
    if query:
        quantitativos = quantitativos.filter(or_(Cargo.id.ilike(f"%{query}%"),Cargo.descricao.ilike(f"%{query}%")))

    # Busca e serializa os dados
    quantitativos = quantitativos.paginate(page=page, per_page=15)
    quantitativos_serializable = [{
            **quantitativo.to_dict(), 
            "cargo": {
                **quantitativo.cargo.to_dict(),
                "cargo_grupo": {**quantitativo.cargo.cargo_grupo.to_dict()}
            }
        } for quantitativo in quantitativos]

    # Renderiza a página
    return render_template("sistema_de_inclusao/alterar_vagas/alterar_vagas.html", voltar_href=url_for('sistema_de_inclusao.home_page'), 
                           quantitativos=quantitativos_serializable,
                           page=page,
                           pages=quantitativos.pages,
                           query=query)


@sistema_de_inclusao_blueprint.route("/consultar_cargo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def alterar_vagas_page_consultar_cargo():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Busca os parâmetros da URL
    cargo_id = request.json.get("cargo_id")
    paginate = request.json.get("paginate", True)
    page = int(request.json.get("page", 1))

    # Organiza os dados de desenvolvimento
    from datetime import date
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.Vaga import Vaga
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from sqlalchemy import or_

    quantitativo = QuantitativoCargo.query\
        .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
        .filter(Cargo.id == cargo_id).first()
    
    qtd_em_folha = Inclusao.query\
        .join(Vaga, Vaga.id == Inclusao.vaga_id)\
        .join(QuantitativoCargo, QuantitativoCargo.id == Vaga.quantitativo_id)\
        .filter(QuantitativoCargo.id == quantitativo.id, or_(Inclusao.data_fim.is_(None), Inclusao.data_fim < date.today())).count()

    vagas = Vaga.vagas_existentes(cargo_id)\
        .order_by(Vaga.id)
    
    if paginate:
        try:
            vagas = vagas\
            .paginate(page=page, per_page=10)
        except NotFound:
            vagas = []
    
    # Organiza as vagas
    vagas_serializable = []
    for vaga in vagas:

        inclusoes = []
        for inclusao in vaga.inclusoes:
            inclusoes.append({
                **inclusao.to_dict(), 
                "vinculo": inclusao.vinculo.vinculo if inclusao.vinculo else "",
                "data_inicio": inclusao.data_inicio.strftime("%d/%m/%Y"), 
                "data_fim": inclusao.data_fim.strftime("%d/%m/%Y") if inclusao.data_fim else ""
            })

        vagas_serializable.append({
            **vaga.to_dict(),
            "unidade": vaga.unidade.to_dict() if vaga.unidade else None,
            "coordenacao_regional": vaga.coordenacao_regional.to_dict() if vaga.coordenacao_regional else None,
            "inclusoes": inclusoes
        })

    quantitativo_serializable = {
            **quantitativo.to_dict(),
            "qtd_em_folha": qtd_em_folha,
            "cargo": {
                **quantitativo.cargo.to_dict(),
                "cargo_grupo": {**quantitativo.cargo.cargo_grupo.to_dict()}
            },
            "vagas": vagas_serializable,
            "pagination": {
                "page": page,
                "pages": vagas.pages
            } if paginate and vagas else None
        }

    # Retorna os dados
    return quantitativo_serializable, 200


@sistema_de_inclusao_blueprint.route("/salvar_vagas", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Inclusão", descricao_nivel_minimo="Usuário")
def alterar_vagas_page_salvar_vagas():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (POST) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """

    # Busca os parâmetros da URL
    cargo_id = request.json.get("cargo_id")
    vagas_marcadas = request.json.get("vagas_marcadas", [])
    total_por_lei = int(request.json.get("total_por_lei"))

    # Organiza os dados de desenvolvimento
    from datetime import date
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.Vaga import Vaga
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from sqlalchemy import or_

    # Verifica a diferença entre o total de vagas por lei e o quantitativo do cargo
    quantitativo = QuantitativoCargo.query\
        .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
        .filter(Cargo.id == cargo_id).first()
    dif = total_por_lei - quantitativo.qtd
    
    # Necessário aumentar o quantitativo do cargo
    if dif > 0:

        # Reabilita as vagas extintas associadas e com inclusão ainda em folha
        vagas_associadas_em_folha = Vaga.vagas_extintas(cargo_id)\
            .filter(Vaga.unidade_id.isnot(None),
                    Inclusao.id.isnot(None),
                    or_(Inclusao.data_fim.is_(None), Inclusao.data_fim > datetime.now()))\
            .all()
        while dif > 0 and vagas_associadas_em_folha:
            vaga = vagas_associadas_em_folha.pop(0)
            vaga.extinta = False
            dif -= 1

        # Reabilita as vagas extintas associadas e sem inclusão em folha
        vagas_associadas = Vaga.vagas_extintas(cargo_id)\
            .filter(Vaga.unidade_id.isnot(None),
                    Inclusao.id.isnot(None),
                    Inclusao.data_fim < datetime.now())\
            .all()
        while dif > 0 and vagas_associadas:
            vaga = vagas_associadas.pop(0)
            vaga.extinta = False
            dif -= 1

        # Se ainda precisar de vagas, reabilita as vagas extintas não associadas
        vagas_nao_associadas = Vaga.vagas_extintas(cargo_id)\
            .filter(Vaga.unidade_id.is_(None)).all()
        while dif > 0 and vagas_nao_associadas:
            vaga = vagas_nao_associadas.pop(0)
            vaga.extinta = False
            dif -= 1

        # Se ainda precisar de vagas, cria novas vagas
        while dif > 0:
            vaga = Vaga(quantitativo_id=quantitativo.id, extinta=False)
            vaga.save()
            dif -= 1

    # Necessário diminuir o quantitativo do cargo
    else:

        # Inicia pelas vagas livres e não associadas a uma unidade
        vagas_associadas = Vaga.vagas_disponiveis(cargo_id)\
            .filter(Vaga.unidade_id.is_(None)).all()
        dif = abs(dif)
        while dif > 0 and vagas_associadas:
            vaga = vagas_associadas.pop(0)
            vaga.extinta = True
            dif -= 1

        # Se ainda precisar de vagas, utiliza as vagas marcadas
        while dif > 0 and vagas_marcadas:
            vaga_id = vagas_marcadas.pop(0)
            vaga = Vaga.query.filter(Vaga.id == vaga_id).first()
            if vaga:
                vaga.extinta = True
                dif -= 1

        if dif > 0:

            # Avisa o usuário que ainda é necessário extinguir vagas
            Vaga.rollback()
            logging.error(f"Ainda é necessário extinguir {dif} vagas.")
            return {"error": f"Ainda é necessário extinguir {dif} vagas."}, 400
        
    # Salva as alterações no banco de dados
    quantitativo.qtd = total_por_lei
    quantitativo.save()
    return {"success": "Vagas atualizadas com sucesso."}, 200