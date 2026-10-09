# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import datetime

# Imports de terceiros
from sqlalchemy import or_

# Imports locais
from ...config.requests import requests_session
from app.config.db import db
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.sistema_de_acessos.Acesso import Acesso
from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
from app.models.sistema_de_acessos.Sistema import Sistema
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_agendamentos.Agendamento import Agendamento
from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.sistema_de_acessos.AcessoDetalhado import AcessoDetalhado
from app.services.sistema_de_acessos.perfis_acesso import (
    aplicar_join_perfil,
    nivel_pode_ser_gravado,
    nome_do_nivel_na_listagem,
)

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def get_sistemas() -> list:
    """
    Função para buscar os sistemas.
    """

    # Busca os sistemas
    sistemas = Sistema.query.all()

    # Retorna os sistemas
    return sistemas


def get_niveis_acesso() -> list:
    """
    Função para buscar os níveis de acesso.
    """

    # Busca os níveis de acesso
    niveis_acesso = NivelAcesso.query.all()

    # Retorna os níveis de acesso
    return niveis_acesso


def get_acessos_paginated(query: str = None, page: int = 1, per_page: int = 10) -> dict:
    """
    Função para buscar os acessos.

    Args:
        query (str): Query de busca.
        page (int): Página atual.
        per_page (int): Quantidade de itens por página.

    Returns:
        dict: Dicionário com os acessos.
    """

    # Busca a lista de acessos
    query_result = aplicar_join_perfil(
        Acesso.query\
        .join(Usuario, Usuario.id == Acesso.usuario_id)\
        .join(Servidor, Servidor.id == Usuario.servidor_id)\
        .join(Sistema, Sistema.id == Acesso.sistema_id)\
        .join(NivelAcesso, NivelAcesso.id == Acesso.nivel_acesso_id)
    ).with_entities(
            Acesso.id.label('acesso_id'),
            Servidor.nome.label('nome_servidor'),
            Servidor.cpf.label('cpf_servidor'),
            Sistema.nome.label('nome_sistema'),
            Sistema.id.label('sistema_id'),
            nome_do_nivel_na_listagem().label('descricao_nivel_acesso'),
            NivelAcesso.id.label('nivel_acesso_id'))
    
    # Filtra os resultados
    if query:
        query_result = query_result.filter(or_(
            Servidor.nome.ilike(f'%{query}%'),
            Servidor.cpf.ilike(f'%{query}%'),
            Sistema.nome.ilike(f'%{query}%'),
            nome_do_nivel_na_listagem().ilike(f'%{query}%')))
    
    # Ordena os resultados
    query_result = query_result.order_by(Servidor.id.asc())

    # Paginação
    query_result = query_result.paginate(page=page, per_page=per_page)
    
    # Retorna os acessos
    return {
        "acessos": query_result.items,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }


def conceder_acesso_to_usuario(cpf: str, sistema_id: str, nivel_acesso_id: str):
    """
    Função para conceder acesso a um usuário em um sistema.
    """
    
    # Busca o servidor
    servidor = Servidor.query.filter(Servidor.cpf == cpf).first()
    if not servidor:
        return {"status": "error", "message": "Servidor não encontrado."}
    
    # Verifica se o servidor já possui usuário
    usuario = Usuario.query.filter(Usuario.servidor_id == servidor.id).first()
    if not usuario:
        return {"status": "error", "message": "O servidor não possui um usuário cadastrado."}
    
    if not nivel_pode_ser_gravado(sistema_id, nivel_acesso_id):
        return {"status": "error", "message": "Esse nível não é um perfil do sistema selecionado."}

    # Verifica se o usuário já possui acesso ao sistema
    acesso = Acesso.query.filter(Acesso.usuario_id == usuario.id, Acesso.sistema_id == sistema_id).first()
    if acesso:

        # Atualiza o nível de acesso
        acesso.nivel_acesso_id = nivel_acesso_id
        
        # Salva no banco de dados
        db.session.commit()

        # Retorna a mensagem de sucesso
        return {"status": "success", "message": "Acesso atualizado com sucesso."}
    
    # Dá acesso ao sistema
    usuario.acessos.append(Acesso(
        usuario_id=usuario.id,
        sistema_id=sistema_id,
        nivel_acesso_id=nivel_acesso_id))
    
    # Salva no banco de dados
    db.session.commit()

    # Retorna a mensagem de sucesso
    return {"status": "success", "message": "Acesso concedido com sucesso."}


def remove_acesso_from_usuario(acesso_id: str):
    """
    Função para remover o acesso de um usuário em um sistema.
    """

    # Busca o acesso
    acesso = Acesso.query.filter(Acesso.id == acesso_id).first()
    if not acesso:
        return {"status": "error", "message": "Acesso não encontrado."}
    
    # Remove o acesso
    db.session.delete(acesso)
    
    # Salva no banco de dados
    db.session.commit()

    # Retorna a mensagem de sucesso
    return {"status": "success", "message": "Acesso removido com sucesso."}


def get_usuarios_by_cpf_or_nome(cpf: str) -> list:
    """
    Função para buscar os usuários por CPF ou nome.
    """

    # Busca os usuários
    query_result = (Usuario.query\
        .join(Servidor, Servidor.id == Usuario.servidor_id)
        .with_entities(
            Servidor.nome.label('nome_servidor'),
            Servidor.cpf.label('cpf_servidor'))
        .filter(or_(
            Servidor.cpf.ilike(f'%{cpf}%'),
            Servidor.nome.ilike(f'%{cpf}%')))
        .all())
    
    # Transforma o resultado em uma lista de dicionários serializáveis
    usuarios = []
    for usuario in query_result:
        usuarios.append({
            "nome": usuario.nome_servidor,
            "cpf": usuario.cpf_servidor
        })

    # Retorna a lista de usuários
    return usuarios


# =========================================================================
# Acesso Detalhado
# =========================================================================
def conceder_acesso_detalhado_to_usuario(cpf: str, sistema_id: str, cartao_nome: str):
    """
    Função para conceder acesso detalhado (cartão/dashboard) a um usuário em um sistema.
    """
    
    # Busca o servidor
    servidor = Servidor.query.filter(Servidor.cpf == cpf).first()
    if not servidor:
        return {"status": "error", "message": "Servidor não encontrado."}
    
    # Verifica se o servidor já possui usuário
    usuario = Usuario.query.filter(Usuario.servidor_id == servidor.id).first()
    if not usuario:
        return {"status": "error", "message": "O servidor não possui um usuário cadastrado."}
    
    # Verifica se a permissão detalhada já existe para este cartão
    acesso_detalhado = AcessoDetalhado.query.filter_by(
        usuario_id=usuario.id, 
        sistema_id=sistema_id, 
        cartao_nome=cartao_nome
    ).first()
    
    if acesso_detalhado:
        # Se já existe, apenas garante que está permitido
        acesso_detalhado.permitido = True
        db.session.commit()
        return {"status": "success", "message": f"Acesso ao cartão '{cartao_nome}' atualizado com sucesso."}
    
    # Se não existe, cria a nova permissão
    novo_acesso = AcessoDetalhado(
        usuario_id=usuario.id,
        sistema_id=sistema_id,
        cartao_nome=cartao_nome,
        permitido=True
    )
    
    db.session.add(novo_acesso)
    db.session.commit()

    return {"status": "success", "message": f"Acesso ao cartão '{cartao_nome}' concedido com sucesso."}


def sistema_de_acessos_detalhado_service(cpf_servidor: str, sistema_id: str, sistema_nome: str, cartao_nome: str, permissao: str, request_type: str):
    try:
        if request_type == "POST":
            response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_acessos_detalhado",
                                            json={"cpf_servidor": cpf_servidor, "sistema_id": sistema_id, "sistema_nome": sistema_nome, "cartao_nome": cartao_nome, "permissao": permissao},
                                            timeout=300)
        elif request_type == "PUT":
            response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_acessos_detalhado",
                                            json={"cpf_servidor": cpf_servidor, "sistema_id": sistema_id, "sistema_nome": sistema_nome, "cartao_nome": cartao_nome, "permissao": permissao},
                                            timeout=300)

        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na requisição de liberar acesso detalhado para o servidor.")

    except Exception as e:
        logging.error(f"Erro Service: sistema_de_acessos_detalhado_service. Erro na requisição de liberar acesso detalhado para o servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na requisição de liberar acesso detalhado para o servidor.", "data": "error"}
    else:
        return response