# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, render_template, request

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_empenhos.buscar_empenhos import *

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_empenhos_blueprint = Blueprint('sistema_de_empenhos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_empenhos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de empenhos.

    - /home (GET) - Rota para a página inicial do sistema de empenhos.

    Returns:
        render_template: Template HTML da página inicial do sistema de empenhos.
    """

    # Renderiza a página
    return render_template("sistema_de_empenhos/home/home.html", hide_btn_voltar=True)


@sistema_de_empenhos_blueprint.route("/buscar_empenhos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page_buscar_empenhos():
    """
    Rota para buscar os valores de empenho do sistema.
    """

    try:

        # Busca os parâmetros da URL
        query = request.args.get('query', default=None, type=int)

        # Busca os dados no SIOFI
        if query:
            data = buscar_empenhos(query).to_dict('records')
        else:
            data = None

        # Renderiza a página
        return render_template("sistema_de_empenhos/migrar_empenhos/migrar_empenhos.html", data=data, query=query)
    
    except Exception as e:
        logging.info(str(e) + "\n" + traceback.format_exc())
        flash("Erro ao buscar os empenhos.", "error")
        return render_template("sistema_de_empenhos/migrar_empenhos/migrar_empenhos.html", error=str(e))


@sistema_de_empenhos_blueprint.route("/calcular_migracoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page_calcular_migracoes():
    """
    Rota para calcular as mudanças necessárias.
    """

    # Busca os parâmetros da URL
    query = request.args.get('query', default=None, type=int)

    # Calcula as alterações necessárias
    data, transferencias = calcular_migracoes()

    # Renderiza a página
    return render_template("sistema_de_empenhos/migrar_empenhos/migrar_empenhos.html", data=data.to_dict('records'), transferencias=transferencias.to_dict('records'), query=query)


@sistema_de_empenhos_blueprint.route("/migrar_empenhos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Empenhos", descricao_nivel_minimo="Usuário")
def migrar_empenhos_page_migrar_empenhos():
    """
    Rota para enviar as mudanças necessárias para o SIOFI.
    """

    # Busca os parâmetros do formulário
    sequencial = request.json.get('sequencial')
    
    try:

        # Calcula as alterações necessárias
        migrar_empenhos(sequencial)

        # Retorna o status
        return {"status": "success", "message": "Migrações realizadas com sucesso."}, 200
    
    except Exception as e:
        logging.info(str(e) + "\n" + traceback.format_exc())
        return {"status": "error", "message": str(e)}, 500