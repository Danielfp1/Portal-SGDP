# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para limpar a coluna fc_id para todos os registros com fc_id Não Nulo na tabela sgdp_sistema_de_fcs_servidores."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def limpar_fc_id(confirmar_limpeza=True):
    """
    Define NULL na coluna cod_fc para todos os registros com fc_id Não Nulo na tabela sgdp_sistema_de_fcs_servidores.
    """
    from app.config.config import create_context

    app = create_context()
    with app.app_context():
        print("=== LIMPEZA DE RUBRICAS PARA CARACTERISTICA LIKE 'Grat%' ===\n")

        # Contar registros afetados antes
        query_count = text("""
            SELECT COUNT(*) FROM sgdp_sistema_de_fcs_servidores
            WHERE fc_id IS NOT NULL
        """)
        total_afetados = db.session.execute(query_count).scalar()
        print(f"Total de registros que serão atualizados: {total_afetados}")

        if total_afetados == 0:
            print("Nenhum registro encontrado para atualizar.")
            return

        # Executar update
        query_update = text("""
            UPDATE sgdp_sistema_de_fcs_servidores
            SET fc_id = NULL
            WHERE fc_id IS NOT NULL
        """)
        try:
            resultado = db.session.execute(query_update)
            db.session.commit()
            print(f"Registros atualizados: {resultado.rowcount}")
        except Exception as e:
            print(f"Erro ao atualizar registros: {e}")
            db.session.rollback()

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    limpar_fc_id(confirmar_limpeza=True)