"""FC/GRAT: tipo de afastamento na substituicao

Revision ID: 9cf3e6f96259
Revises: ae373d6b9477
Create Date: 2026-12-01 15:23:09.716135

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9cf3e6f96259'
down_revision = 'ae373d6b9477'
branch_labels = None
depends_on = None

TABELA = 'SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SUBSTITUICOES'
CHECK = 'CK_FCGRAT_SUBSTITUICAO_TIPO_AFASTAMENTO'


def upgrade():
    with op.batch_alter_table(TABELA, schema=None) as batch_op:
        batch_op.add_column(sa.Column('tipo_afastamento', sa.String(length=30), nullable=True))

    # O autogenerate não detecta CHECK novo em tabela existente: incluído à mão (mesma regra do model).
    op.create_check_constraint(
        CHECK, TABELA,
        "tipo_afastamento IS NULL OR tipo_afastamento IN ('LICENCA_MEDICA', 'LICENCA_MATERNIDADE', 'FERIAS', 'OUTRO')",
    )


def downgrade():
    op.drop_constraint(CHECK, TABELA, type_='check')

    with op.batch_alter_table(TABELA, schema=None) as batch_op:
        batch_op.drop_column('tipo_afastamento')