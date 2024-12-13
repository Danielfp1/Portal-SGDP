# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask_login import current_user

# Imports locais

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def get_nivel_acesso_usuario(sistema: str) -> int:
    """
    Retorna o nível de acesso do usuário em um sistema.

    Args:
        sistema (str): Nome do sistema a ser pesquisado.

    Returns:
        int: Nível de acesso do usuário ou 0 caso não encontre.
    """

    # Busca o nível de acesso do usuário
    for acesso in current_user.acessos:
        if acesso.sistema.nome == sistema:
            return acesso.nivel_acesso.nivel
        
    # Retorna 0 caso não encontre o nível de acesso
    return 0