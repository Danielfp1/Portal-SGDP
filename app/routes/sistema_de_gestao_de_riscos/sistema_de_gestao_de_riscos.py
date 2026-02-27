# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session
from sqlalchemy.exc import DBAPIError

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_gestao_de_riscos.sistema_de_gestao_de_riscos_alocar_setores_page_importar_servidores import *
from ...services.sistema_de_gestao_de_riscos.sistema_de_gestao_de_riscos_editar_servidor_page import importar_servidores_editar_service, buscar_servidor_details, editar_servidor_sgg
from ...models.sistema_de_gestao_de_riscos.Funcionario import Funcionario

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_gestao_de_riscos_blueprint = Blueprint('sistema_de_gestao_de_riscos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_gestao_de_riscos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de gestão de riscos.
    """

    # Renderiza a página
    return render_template("sistema_de_gestao_de_riscos/home/home.html", hide_btn_voltar=True)


@sistema_de_gestao_de_riscos_blueprint.route("/alocar_setores_page")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def alocar_setores_page():
    """
    Rota para a página de alocação de setores.
    """

    # Busca os parâmetros da página
    codigo_estabelecimento = request.args.get('query')

    try:
        servidores = importar_servidores_sgg(codigo_estabelecimento) if codigo_estabelecimento else None
        setores = importar_setores_sgg(codigo_estabelecimento) if codigo_estabelecimento else None

        if servidores:
            servidores = importar_funcoes_servidores_service(servidores, setores)

        # Renderiza a página
        return render_template("sistema_de_gestao_de_riscos/alocar_setores/alocar_setores.html",
                                hide_btn_voltar=False, 
                                query=codigo_estabelecimento, 
                                servidores=servidores, 
                                setores=setores,
                                setor_padrao=setores[0]["setor"] if setores else None)
    
    except Exception as e:
        flash(str(e), "error")
        return render_template("sistema_de_gestao_de_riscos/alocar_setores/alocar_setores.html",
                                hide_btn_voltar=False, 
                                query=codigo_estabelecimento, 
                                servidores=None, 
                                setores=None,
                                setor_padrao=None)


@sistema_de_gestao_de_riscos_blueprint.route("/alocar_setores_page/alocar_setores", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def alocar_setores_page_alocar_setores():
    """
    Rota para a alocação de setores pelo Selenium.
    """

    try:

        # Busca os parâmetros da página
        mudancas = request.json.get('mudancas', [])
        codigo_estabelecimento = request.json.get('codigoEstabelecimento', None)

        # Diferencia os cargos
        diferenciar_cargos(mudancas, codigo_estabelecimento)

        # Busca os servidores do sistema SGG
        resultado = alocar_setores_service(mudancas)

        # Retorna o resultado
        return resultado, 200
    
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    


@sistema_de_gestao_de_riscos_blueprint.route("/alocar_setores_page/alocar_setores_sgg", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def alocar_setores_page_alocar_setores_sgg():
    try:
        # Busca os parâmetros da página
        codigo_estabelecimento = int(request.json.get('codigoEstabelecimento', None))
        mudancas = request.json.get('mudancas', [])
        _servidores_editar = request.json.get('servidores_editar', None)

        # Adiciona servidores únicos na sessão, para ser buscado na página de editar servidor
        if ('servidores_editar' not in session) or not (isinstance(session["servidores_editar"], list)):
            session['servidores_editar'] = []
        for servidor in _servidores_editar:
            servidores_editar = session['servidores_editar']
            servidores_editar.append(servidor)
            session["servidores_editar"] = servidores_editar

        # Aloca os setores dos servidores
        resultado = alocar_setores_service_sgg(codigo_estabelecimento, mudancas)

        # Retorna o resultado
        return resultado, 200
    
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    



@sistema_de_gestao_de_riscos_blueprint.route("/alocar_setores_page/analise_automatica", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def alocar_setores_page_analise_automatica():
    """
    Rota para a alocação de setores pelo Selenium.
    """

    try:

        # Busca os parâmetros da página
        mudancas = request.json.get('mudancas', [])
        codigo_estabelecimento = request.json.get('codigoEstabelecimento', None)

        # Diferencia os cargos
        diferenciar_cargos(mudancas, codigo_estabelecimento)

        # Busca os servidores do sistema SGG
        resultado = alocar_setores_service(mudancas)

        # Retorna o resultado
        return resultado, 200

    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    

@sistema_de_gestao_de_riscos_blueprint.route("/limpar_setores_page")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def limpar_setores_page():
    """
    Rota para a página de limpar setores.
    """

    # Busca os parâmetros da página
    codigo_estabelecimento = request.args.get('query')

    # Busca os servidores do sistema SGG
    setores = importar_setores_service(codigo_estabelecimento) if codigo_estabelecimento else None
    if setores:
        setores = setores[1:]  # Remove o setor padrão

    # Renderiza a página
    return render_template("sistema_de_gestao_de_riscos/limpar_setores/limpar_setores.html",
                            hide_btn_voltar=False, 
                            query=codigo_estabelecimento, 
                            setores=setores)


@sistema_de_gestao_de_riscos_blueprint.route("/limpar_setores_page/limpar_setores", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def limpar_setores_page_limpar_setores():
    """
    Rota para a página de limpar setores.
    """

    try:

        # Busca os parâmetros da página
        setores = request.json.get('mudancas', [])
        codigo_estabelecimento = request.json.get('codigoEstabelecimento', None)

        # Limpa os funcionários e cargos dos setores do estabelecimento
        resultado = limpar_setores_service(setores, codigo_estabelecimento)

        # Retorna o resultado
        return resultado, 200
    
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500


@sistema_de_gestao_de_riscos_blueprint.route("/editar_servidor_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def editar_servidor_page():
    servidor_details = []
    setores_escola = None
    servidores_editar = importar_servidores_editar_service()
    codigo_rh = request.args.get('query')

    try:
        if request.method == "GET":
            codigo_rh = request.args.get('query')
        if request.method == "POST":
            funcionario = Funcionario()
            funcionario.codigo_rh = request.form.get("servidor_codigo_rh")
            funcionario.id_empresa = request.form.get("servidor_id_empresa")
            funcionario.id_setor = request.form.get("servidor_setor")

            editar_servidor_sgg(funcionario)

            flash(rf"Servidor [{funcionario.codigo_rh}] editado com sucesso.", "info")

        if codigo_rh:
            servidor_details, setores_escola = buscar_servidor_details(codigo_rh)

        return render_template("sistema_de_gestao_de_riscos/editar_servidor/editar_servidor.html",
                                    hide_btn_voltar=False,
                                    servidor_details=servidor_details,
                                    setores_escola=setores_escola,
                                    servidores_editar=servidores_editar)
        
    except Exception as e:
        flash(str(e), "error")
        return render_template("sistema_de_gestao_de_riscos/editar_servidor/editar_servidor.html",
                                hide_btn_voltar=False,
                                servidor_details=servidor_details,
                                setores_escola=setores_escola,
                                servidores_editar=servidores_editar)