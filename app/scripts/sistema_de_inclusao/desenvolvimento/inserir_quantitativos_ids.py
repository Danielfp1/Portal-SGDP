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
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Cargo import Cargo
from app.models.sistema_de_inclusao.Vaga import Vaga
from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        vagas = Vaga.query.all()
        for vaga in vagas:
            quantitativo = QuantitativoCargo.query.filter(QuantitativoCargo.cargo_id == vaga.cargo_id).first()
            vaga.quantitativo_id = quantitativo.id
            print(vaga.cargo_id)
        db.session.commit()