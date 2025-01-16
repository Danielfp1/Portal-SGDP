# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import session
from werkzeug.security import generate_password_hash, check_password_hash

# Imports locais
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.sistema_de_acessos.Usuario import Usuario
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.encode_utils import encode_string

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def autenticacao(cpf: str, senha: str) -> dict:
    """
    Função para autenticar o usuário.

    Args:
        cpf (str): CPF do servidor.
        senha (str): Senha do servidor.

    Returns:
        dict: Dicionário com o status da autenticação.
    """

    # Formatar CPF
    cpf = formatar_cpf(cpf)

    # Buscar servidor pelo CPF
    try:
        usuario = Usuario.query.join(Servidor, Usuario.servidor_id == Servidor.id).filter(Servidor.cpf == cpf).first()
    except Exception as e:
        logging.error("Erro na conexão com o banco de dados em autenticacao(): " + str(e) + "\n" + traceback.format_exc())
        return {"status": "error", "message": "Erro na conexão com o banco de dados.", "usuario": None}

    # Verifica se o usuário existe
    if not usuario:
        return {"status": "error", "message": "Usuário não encontrado.", "usuario": None}
    
    # Verifica se a senha está correta
    if not check_password_hash(usuario.hash_senha, senha):
        return {"status": "error", "message": "Senha incorreta.", "usuario": None}

    # Retorna o usuário encontrado
    return {"status": "success", "mensagem": "Usuário encontrado.", "usuario": usuario}


def valida_login(cpf: str) -> dict:
    """
    Função para validar o CPF de um servidor.

    Args:
        cpf (str): CPF do servidor.

    Returns:
        dict: Dicionário com o status da validação.
    """

    # Formatar CPF
    cpf = formatar_cpf(cpf)

    # Procura um servidor com o CPF
    try:
        servidor = Servidor.query.filter(Servidor.cpf == cpf).first()
        usuario = Usuario.query.join(Servidor, Usuario.servidor_id == Servidor.id).filter(Servidor.cpf == cpf).first()
    except Exception as e:
        logging.error("Erro na conexão com o banco de dados em valida_login(): " + str(e) + "\n" + traceback.format_exc())
        return {"status": "error", "message": "Erro na conexão com o banco de dados.", "servidor": None}

    # Verifica se o servidor existe
    if not servidor:
        return {"status": "error", "message": "Servidor não encontrado.", "servidor": None}
    
    # Verifica se já existe um usuário cadastrado com esse CPF
    if usuario:
        return {"status": "error", "message": "Já existe um usuário cadastrado com esse CPF.", "servidor": None}
    
    return {"status": "success", "message": "Servidor encontrado.", "servidor": servidor}


def cadastrar_usuario(servidor: Servidor, senha: str) -> Usuario:
    """
    Função para cadastrar um usuário.

    Args:
        servidor (Servidor): Servidor a ser cadastrado.
        senha (str): Senha do servidor.

    Returns:
        Usuario: Usuário cadastrado.
    """

    # Cria um novo usuário
    usuario = Usuario()
    usuario.servidor_id = servidor.id
    usuario.hash_senha = generate_password_hash(senha)

    # Salva o usuário no banco
    try:
        db.session.add(usuario)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error("Erro na conexão com o banco de dados em cadastrar_usuario(): " + str(e) + "\n" + traceback.format_exc())
        return {"status": "error", "message": "Erro na conexão com o banco de dados.", "usuario": None}

    return usuario


def alterar_senha_service(usuario: Usuario, senha: str) -> bool:
    """
    Função para alterar a senha de um usuário.

    Args:
        usuario (Usuario): Usuário a ter a senha alterada.
        senha (str): Nova senha do usuário.

    Returns:
        dict: Dicionário com o status da alteração.
    """

    # Altera a senha do usuário
    usuario.hash_senha = generate_password_hash(senha)

    # Salva a senha no banco
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error("Erro na conexão com o banco de dados em alterar_senha_service(): " + str(e) + "\n" + traceback.format_exc())
        return {"status": "error", "message": "Erro ao alterar senha."}

    return {"status": "success", "message": "Senha alterada com sucesso."}


def save_user_data():
    """
    Salva os dados de um usuário em um arquivo codificado.
    """

    # Chaves específicas a serem salvas
    keys = ["Expresso", "Goias360", "Modulacao", "SEI"]

    # Filtra as chaves
    encoded_content = ""
    for key in keys:
        if "usuario_" + key in os.environ:
            encoded_content = encoded_content + (f"usuario_{key}={os.getenv('usuario_Expresso')}\n")
            encoded_content = encoded_content + (f"senha_{key}={os.getenv('senha_Expresso')}\n")

    # Codfica o conteúdo
    encoded_content = encode_string(encoded_content, "tmp/.user")