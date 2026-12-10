"""FC/GRAT: tipo de vínculo COMISSIONADO

Revision ID: ab9962ad2187
Revises: f6a643eda544
Create Date: 2026-12-10 11:34:49.096852

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'ab9962ad2187'
down_revision = 'f6a643eda544'
branch_labels = None
depends_on = None

# FC/GRAT: tipo de vínculo COMISSIONADO (12 caracteres) -> tipo_vinculo VARCHAR(10) -> VARCHAR(15).
# O SQL Server não altera coluna com CHECK apontando para ela: drop CHECK -> ALTER COLUMN -> create CHECK.
# Migração escrita à mão: o autogenerate não detecta mudança de CHECK e, nesta geração, trouxe também
# remoções de tabelas/colunas de outros módulos (SGDP_CH_MATRIZ_HISTORICO_*, aposentadoria), descartadas.
COLLATION = "SQL_Latin1_General_CP1_CI_AI"
RESTRICOES = (
    ("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES", "CK_FCGRAT_CONCESSAO_VINCULO"),
    ("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SUBSTITUICOES", "CK_FCGRAT_SUBSTITUICAO_VINCULO"),
)
TIPOS_NOVOS = "tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO', 'COMISSIONADO')"
TIPOS_ANTIGOS = "tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO')"


def upgrade():
    for tabela, restricao in RESTRICOES:
        op.drop_constraint(restricao, tabela, type_="check")
        op.alter_column(
            tabela, "tipo_vinculo",
            existing_type=sa.String(length=10, collation=COLLATION),
            type_=sa.String(length=15, collation=COLLATION),
            existing_nullable=False,
        )
        op.create_check_constraint(restricao, tabela, TIPOS_NOVOS)


def downgrade():
    # Falha se já houver linhas COMISSIONADO (não cabem na CHECK antiga); é o comportamento desejado.
    for tabela, restricao in RESTRICOES:
        op.drop_constraint(restricao, tabela, type_="check")
        op.alter_column(
            tabela, "tipo_vinculo",
            existing_type=sa.String(length=15, collation=COLLATION),
            type_=sa.String(length=10, collation=COLLATION),
            existing_nullable=False,
        )
        op.create_check_constraint(restricao, tabela, TIPOS_ANTIGOS)