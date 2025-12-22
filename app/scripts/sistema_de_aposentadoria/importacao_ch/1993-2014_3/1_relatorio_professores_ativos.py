# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os professores efetivos que ingressaram antes de 2014-05-01 e ainda estão ativos."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os

# Imports de terceiros
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():

        # Executa o sql e coloca em uma 
        df = pd.read_sql(f"""SELECT 
                    v.vinculo,
                    s.cpf,
                    s.nome,
                    c.descricao AS cargo,
                    cg.descricao AS grupo_cargo
                FROM SGDP_VINCULOS_ATIVOS v
                INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                INNER JOIN SGDP_CARGOS c ON c.id = v.cargo_id
                INNER JOIN SGDP_CARGOS_GRUPOS cg ON cg.id = c.cargos_grupos_id
                WHERE cg.id = 1
                AND v.data_inicio < '2014-05-01'
            """, db.engine, dtype=str)
        df.to_excel(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\PROFESSORES ATIVOS.xlsx", index=False)