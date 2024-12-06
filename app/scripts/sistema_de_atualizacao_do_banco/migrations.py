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
from flask_migrate import Migrate, upgrade, downgrade, migrate, init

# Imports locais
from app.config.config import create_context
from app.config.db import db

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto
    app = create_context()

    # Inicializa o banco de dados, se necessário, e aplica as migrações
    with app.app_context():

        # logging.info("Removendo flask_migrate...")
        # db.drop_all()
        # shutil.rmtree("migrations")
        
        # logging.info("Iniciando banco de dados...")
        # init()

        logging.info("Criando migrações...")
        migrate(message="Automated migration")
        
        logging.info("Aplicando migrações...")
        upgrade()
        logging.info("Migrações aplicadas com sucesso!")