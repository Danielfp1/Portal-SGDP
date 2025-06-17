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

        # Lê os dados com o Pandas
        df = pd.read_excel(r"C:\Users\02379883130\Desktop\Portal-SGDP\QUANTITATIVOS.xlsx", sheet_name="Planilha1")

        # Popula os dados do quantitativo
        for index, row in df.iterrows():

            # Busca as chaves estrangeiras
            cargo_id = Cargo.query.filter(Cargo.descricao == row['Cargo']).first().id

            # Cria o quantitativo
            quantitativo = QuantitativoCargo(
                cargo_id=cargo_id,
                qtd=row["Total de Vagas"],
                observacao=row["Tipo"])
            db.session.add(quantitativo)

            # Cria as vagas
            for i in range(row["Total de Vagas"]):
                vaga = Vaga(cargo_id=cargo_id)
                db.session.add(vaga)

        db.session.commit()