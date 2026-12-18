# Imports padrões
import os
import sys
import getpass
import argparse
import logging
import subprocess

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from flask_migrate import migrate
from app.config.config import create_context

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def get_git_author() -> str:
    """Obtém o user.name configurado no Git. Se falhar, usa o usuário do SO."""
    try:
        author = subprocess.check_output(
            ["git", "config", "user.name"],
            text=True,
            stderr=subprocess.DEVNULL
        ).strip()
        if author:
            return author
    except (subprocess.SubprocessError, FileNotFoundError):
        pass
    return getpass.getuser()

def parse_args():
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
    app = create_context()

    # Puxa o usuário do Git (sem alterar o título da migration)
    author = get_git_author()

    with app.app_context():
        logging.info(f"Criando migração | Responsável: {author} | Mensagem: '{args.message}'")
        migrate(
            message=args.message,
            x_arg=[f"author={author}"]
        )
        logging.info("Arquivo de migração gerado com sucesso!")