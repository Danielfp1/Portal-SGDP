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
import getpass
import argparse
import logging

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from flask_migrate import upgrade
from app.config.config import create_context

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def parse_args():
    parser = argparse.ArgumentParser(description="Aplica as migrações pendentes no banco de dados.")
    parser.add_argument(
        "-u", "--user",
        type=str,
        default=getpass.getuser(),
        help="Usuário responsável por aplicar o upgrade."
    )
    parser.add_argument(
        "-r", "--revision",
        type=str,
        default="head",
        help="Revisão alvo (padrão: 'head')."
    )
    return parser.parse_args()

if __name__ == "__main__":

    args = parse_args()

    # Cria o contexto
    app = create_context()

    # Inicializa o banco de dados, se necessário, e aplica as migrações
    with app.app_context():

        # logging.info("Iniciando banco de dados...")
        # init()

        # logging.info("Criando migrações...")
        # migrate(message="Automated migration")
        
        logging.info(f"Iniciando upgrade para '{args.revision}' | Responsável: {args.user}")
        upgrade(revision=args.revision)
        logging.info(f"Migrations aplicadas com sucesso por {args.user}!")