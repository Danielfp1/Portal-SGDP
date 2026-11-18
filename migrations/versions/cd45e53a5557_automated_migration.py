"""Automated migration

Revision ID: cd45e53a5557
Revises: 254b41c58464
Create Date: 2026-11-18 11:53:30.198753

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cd45e53a5557'
down_revision = '254b41c58464'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "SGDP_SISTEMA_LP_QUINQUENIOS",
        sa.Column(
            "meses_usufruidos",
            sa.SmallInteger(),
            nullable=False,
            server_default="0",
        ),
    )
    # Quinquênio já marcado como usufruído vale 3 meses. O resto fica 0.
    op.execute(
        "UPDATE SGDP_SISTEMA_LP_QUINQUENIOS "
        "SET meses_usufruidos = 3 "
        "WHERE usufruida = 1"
    )


def downgrade():
    op.drop_column("SGDP_SISTEMA_LP_QUINQUENIOS", "meses_usufruidos")
