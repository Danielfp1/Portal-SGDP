# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from sqlalchemy.exc import DBAPIError

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_consultas_de_pad.sistema_de_consultas_de_pad import *

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_consultas_de_pad_blueprint = Blueprint('sistema_de_consultas_de_pad', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_consultas_de_pad_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Consultas de PAD", descricao_nivel_minimo="Usuário")
def sistema_de_consultas_de_pad_page():
    """
    Rota para a página inicial do sistema de consultas de PAD.
    """
    
    try:
    
        # Obtém parâmetros de consulta
        query = request.args.get("query", default="", type=str)
        
        # Processa a consulta se houver uma query
        if query:
            resultados = consultar_sei(query)

        # Renderiza a página
        return render_template("sistema_de_consultas_de_pad/sistema_de_consultas_de_pad.html", resultados=resultados if query else None, query=query)
    
    except Exception as e:
        
        # Se o erro for de login, abre o modal de login do SEI
        if str(e) == "Login falhou. Verifique suas credenciais.":
            return render_template("sistema_de_consultas_de_pad/sistema_de_consultas_de_pad.html", resultados=None, query=query, abrir_modal_sei=True)
        
        raise e