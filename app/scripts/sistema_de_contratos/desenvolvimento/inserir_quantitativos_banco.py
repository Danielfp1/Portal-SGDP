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
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato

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

# =================================================================================================================================================================
# Cria os registros
# =================================================================================================================================================================

        # Lê os dados com o Pandas
        df = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\scripts\Sistema de Contratos\VAGAS.xlsx", sheet_name="Planilha1")

        # Popula os dados do quantitativo
        for index, row in df.iterrows():

            # Busca as chaves estrangeiras
            cargo_id = Cargo.query.filter(Cargo.descricao == row['Cargo']).first().id

            # Cria o quantitativo
            quantitativo = QuantitativoCargoContrato(
                cargo_id=cargo_id,
                qtd=row["Total de Vagas"],
                observacao=row["Tipo"])
            db.session.add(quantitativo)
            db.session.flush()

            # Cria as vagas
            for i in range(row["Total de Vagas"]):
                vaga = VagaContrato(quantitativo_id=quantitativo.id)
                db.session.add(vaga)

# =================================================================================================================================================================
# Insere as unidades
# =================================================================================================================================================================

        # Lê os dados com o Pandas
        df = pd.read_sql("""
                        SELECT
                            cargo.id AS cargo_id,
                            unidade.id AS unidade_id,
                            unidade.coordenacao_regional_id
                        FROM SGDP_VINCULOS vinculo
                        JOIN SGDP_CARGOS cargo ON vinculo.cargo_id = cargo.id
                        JOIN SGDP_CARGOS_GRUPOS grupo_cargo ON grupo_cargo.id = cargo.cargos_grupos_id
                        JOIN SGDP_UNIDADES unidade ON unidade.id = vinculo.unidade_id
                        JOIN SGDP_COORDENACOES_REGIONAIS coordenacao_regional ON coordenacao_regional.id = unidade.coordenacao_regional_id
                        WHERE
                                cargo.id <> 3129
                            AND
                                grupo_cargo.tipo = 'Contrato Temporario'
                            AND
                                vinculo.vinculo IS NOT NULL AND (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
                        """, db.engine, dtype="str")
        
        # Popula os dados do quantitativo
        for index, row in df.iterrows():

            # Preenche a vaga
            vaga = VagaContrato.query\
                .join(QuantitativoCargoContrato, QuantitativoCargoContrato.id == VagaContrato.quantitativo_id)\
                .filter(QuantitativoCargoContrato.cargo_id == row["cargo_id"], VagaContrato.unidade_id.is_(None))\
                .first()
            
            vaga.unidade_id = row["unidade_id"]
            vaga.coordenacao_regional_id = row["coordenacao_regional_id"]
            print(f'{row['cargo_id']} - {row['unidade_id']} - {row['coordenacao_regional_id']}')

        db.session.commit()