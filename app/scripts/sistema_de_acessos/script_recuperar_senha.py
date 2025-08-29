# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import shutil
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from werkzeug.security import generate_password_hash

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto
    app = create_context()

    # Inicializa o banco de dados, se necessário, e aplica as migrações
    with app.app_context():

        # Busca o usuário
        usuario = Usuario.query\
            .join(Servidor, Servidor.id == Usuario.servidor_id)\
            .filter(Servidor.cpf == '380.736.091-34')\
            .first()
        
        # Atualiza a senha
        usuario.hash_senha = generate_password_hash("123456")

        # Salva no banco
        db.session.commit()