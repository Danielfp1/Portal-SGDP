from werkzeug.security import generate_password_hash, check_password_hash

from app.models.Servidor import Servidor
from app.models.Usuario import Usuario

from app.utils.formatacoes import formatar_cpf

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
    usuario = Usuario.query\
        .join(Servidor, Usuario.servidor_id == Servidor.id)\
        .filter(Servidor.cpf == cpf)\
        .first()

    # Verifica se o usuário existe
    if not usuario:
        return {"status": "error", "message": "Usuário não encontrado.", "usuario": None}
    
    # Verifica se a senha está correta
    if not check_password_hash(usuario.hash_senha, senha):
        return {"status": "error", "message": "Senha incorreta.", "usuario": None}

    # Retorna o usuário encontrado
    return {"status": "success", "mensagem": "Usuário encontrado.", "usuario": usuario}