# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
    Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD.
"""
    # Utilize o comando [python app\scripts\sistema_de_atualizacao_do_banco\migrate.py -m "Sua mensagem de migration"] para fazer uma migração com mensagem, do contrário dará erro.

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
from flask_migrate import migrate
from app.config.config import create_context

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def parse_args():

    # Migrate agora exige mensagem. Utilize: [python app\scripts\sistema_de_atualizacao_do_banco\migrate.py -m "Sua mensagem de migration"]

    parser = argparse.ArgumentParser(description="Gera uma nova migração de banco de dados.")
    parser.add_argument(
        "-m", "--message",
        type=str,
        required=True,
        help="Descrição da alteração realizada no banco."
    )

    return parser.parse_args()

if __name__ == "__main__":

    args = parse_args()
    
    # Cria o contexto
    app = create_context()

    # Formata a mensagem final que irá para o histórico do Alembic
    author = getpass.getuser()
    full_message = f"[{author}] {args.message}"

    # Inicializa o banco de dados, se necessário, e aplica as migrações
    with app.app_context():

        # logging.info("Iniciando banco de dados...")
        # init()

        logging.info(f"Criando migração | Responsável: {author} | Mensagem: '{args.message}'")
        migrate(message=full_message)
        logging.info("Arquivo de migração gerado com sucesso!")
        
        # logging.info("Aplicando migrações...")
        # upgrade()
        # logging.info("Migrações aplicadas com sucesso!")