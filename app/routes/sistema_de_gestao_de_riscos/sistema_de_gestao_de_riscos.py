# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from sqlalchemy.exc import DBAPIError

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_gestao_de_riscos.sistema_de_gestao_de_riscos_alocar_setores_page_importar_servidores import importar_servidores_service, importar_setores_service, importar_funcoes_servidores_service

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


@sistema_de_gestao_de_riscos_blueprint.route("/alocar_setores")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Usuário")
def alocar_setores_page():
    """
    Rota para a página de alocação de setores.
    """

    # Busca os parâmetros da página
    page = request.args.get('page', 1, type=int)
    codigo_estabelecimento = request.args.get('query')

    # Busca os servidores do sistema SGG
    servidores = importar_servidores_service(codigo_estabelecimento) if codigo_estabelecimento else None
    setores = importar_setores_service(codigo_estabelecimento) if codigo_estabelecimento else None

    # Insere as funções dos servidores
    if servidores:
        servidores = importar_funcoes_servidores_service(servidores)

    # Renderiza a página
    return render_template("sistema_de_gestao_de_riscos/alocar_setores/alocar_setores.html",
                            hide_btn_voltar=False, 
                            query=codigo_estabelecimento, 
                            servidores=servidores, 
                            setores=setores,
                            page=page, 
                            pages=1)