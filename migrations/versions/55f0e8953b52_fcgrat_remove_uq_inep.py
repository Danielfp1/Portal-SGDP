"""FC/GRAT: remove a UNIQUE do INEP das escolas

Revision ID: 55f0e8953b52
Revises: 26fb566dbb5f
Create Date: 2026-11-23 15:50:00

Migracao manual. O autogenerate nao detecta a remocao de UNIQUE constraint no
SQL Server, e a 26fb566dbb5f foi aplicada sem ela. Com a UQ, so uma escola sem
INEP pode existir (UNIQUE aceita um unico NULL). A unicidade do INEP informado
e garantida no service; o indice nao unico IX_FCGRAT_ESCOLA_INEP ja existe.
"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '55f0e8953b52'
down_revision = '26fb566dbb5f'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint('UQ_FCGRAT_ESCOLAS_INEP', 'SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS', type_='unique')


def downgrade():
    # So funciona se nao houver mais de uma escola sem INEP nem INEP repetido.
    op.create_unique_constraint('UQ_FCGRAT_ESCOLAS_INEP', 'SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS', ['inep'])
