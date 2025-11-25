# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import date
# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for
from sqlalchemy import create_engine

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_acessos.sistema_de_acessos import (get_acessos_paginated)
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



@sistema_de_fcs_e_grat_blueprint.route("/consultar_categoria")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def consultar_categoria_fcs(status_inativa=False):
    print(">>> Rota /consultar_categoria foi chamada!")
    
    status = request.args.get("status", "Todas", str)
  
    if status == "Inativas":
        status_inativa = True
    
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/consultar_gerais', json={"status_inativa": status_inativa}, headers={"Content-Type": "application/json"})
    data = response.json()
    categorias = data.get("gerais", [])
    
     # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")
    
    return render_template('sistema_de_fcs_e_grat/consultar_categorias_fcs/consultar_categorias_fcs.html', nivel_acesso=nivel_acesso, categorias=categorias)



@sistema_de_fcs_e_grat_blueprint.route("/gerenciar_fcs")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def gerenciar_fcs_route(simbolo=None):

    simbolo = request.args.get("simbolo")  
    status = request.args.get("status", "Todas", str)
    
    status_inativa = (status == "Inativas")
    filtrar_status = (status != "Todas")

    # Define flag para status inativa
    status_inativa = False
    if status == "Inativas":
        status_inativa = True

    # Faz requisição à API interna
    # response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/gerenciar_fcs',json={"simbolo": simbolo,"status_inativa": status_inativa},headers={"Content-Type": "application/json"})
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/gerenciar_fcs',params={ "simbolo": simbolo,"filtrar_status": filtrar_status,"status_inativa": status_inativa},headers={"Content-Type": "application/json"})


    # Extrai os dados retornados
    data = response.json()
    categorias = data.get("categorias", []) 

    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    return render_template('sistema_de_fcs_e_grat/gerenciar_fcs/gerenciar_fcs.html',nivel_acesso=nivel_acesso,categorias=categorias)


@sistema_de_fcs_e_grat_blueprint.route("/analise_de_afastamento")
@login_requerido()
@acesso_requerido(sistema="Sistema de FCs e GRAT", descricao_nivel_minimo="Usuário")
def analise_de_afastamento_route():
    
    # Os usuario vai escolher e aqui nos vamos pegar os filtros!
    mes = request.args.get("mes", type=int)
    ano = request.args.get("ano", type=int)
    page = request.args.get('page', default=1, type=int)
    pages = request.args.get("pages", None)
    nome_servidor = request.args.get("nome_servidor", "")
    tipo_ocorrencia = request.args.get("tipo_ocorrencia", "")
    tipo_gratificacao = request.args.get("tipo_gratificacao", "")

    nivel_acesso = get_nivel_acesso_usuario("Sistema de FCs e GRAT")

    servidores = []
    gratificacoes = []
    
    # Buscar todas as gratificações disponiveis
    gratificacoes_response = requests_session.get(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/analise_de_afastamento',
        json={} #sem filtros, retornará todas
    )
    grat_data = gratificacoes_response.json()
    gratificacoes = grat_data.get("gratificacoes", [])
    # Só faz a requisição se tiver mês/ano ou tipo_gratificacao
    if (mes and ano) or tipo_gratificacao:
        payload = {
            "mes": mes,
            "ano": ano,
            "nome_servidor": nome_servidor,
            "tipo_ocorrencia": tipo_ocorrencia, 
            "tipo_gratificacao": tipo_gratificacao,
            "page": page,
            "page_size": 15
        }
        # remover chaves com valor None para não quebrar a API
        payload = {chave: valor for chave, valor in payload.items() if valor}
        
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/analise_de_afastamento',
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        data = response.json()
        servidores = data.get("servidores", [])
        gratificacoes = data.get("gratificacoes", [])
        pages = data.get("paginas_total", 1)
    # if mes and ano:
    #     response = requests_session.get(
    #         f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/analise_de_afastamento',
    #         json={
    #             "mes": mes,
    #             "ano": ano,
    #             "nome_servidor": nome_servidor,
    #             "tipo_ocorrencia": tipo_ocorrencia, 
    #             "tipo_gratificacao": tipo_gratificacao,
    #             "page": page,
    #             "page_size": 15
    #         },
    #         headers={"Content-Type": "application/json"}
    #     )
    #     data = response.json()
    #     servidores = data.get("servidores", [])
    #     gratificacoes = data.get("gratificacoes", [])
    #     pages = data.get("paginas_total", 1)
        
    return render_template(
        'sistema_de_fcs_e_grat/analise_de_afastamento/analise_de_afastamento.html',
        nivel_acesso=nivel_acesso,
        servidores=servidores,
        gratificacoes=gratificacoes,
        mes=mes,
        ano=ano,
        query=nome_servidor,
        tipo_ocorrencia=tipo_ocorrencia,
        tipo_gratificacao=tipo_gratificacao,
        current_year=date.today().year,
        page=page,
        pages=pages
    )
    


