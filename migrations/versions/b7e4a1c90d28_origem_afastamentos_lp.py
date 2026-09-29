"""origem em SGDP_SISTEMA_LP_AFASTAMENTOS

Revision ID: b7e4a1c90d28
Revises: 9431ae151be6
Create Date: 2026-09-28 15:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b7e4a1c90d28"
down_revision = "d3e59c657448"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "SGDP_SISTEMA_LP_AFASTAMENTOS",
        sa.Column("origem", sa.NVARCHAR(length=20), nullable=True),
    )
    # Linha antiga com o sufixo fica gevan. O texto do tipo e sujeito_confirmacao não mudam.
    op.execute(
        "UPDATE SGDP_SISTEMA_LP_AFASTAMENTOS "
        "SET origem = N'gevan' "
        "WHERE RTRIM(tipo_de_ocorrencia) LIKE N'%registro_manual'"
    )


def downgrade():
    op.drop_column("SGDP_SISTEMA_LP_AFASTAMENTOS", "origem")
