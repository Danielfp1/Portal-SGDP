"""perfis de nivel por sistema

Revision ID: f3a8c1d04e27
Revises: b6047f58cd31
Create Date: 2026-10-08 16:50:00.000000

"""
from datetime import datetime

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f3a8c1d04e27"
down_revision = "b6047f58cd31"
branch_labels = None
depends_on = None

# SISTEMA_LP_ID em sgdp (sistema Licença Prêmio).
SISTEMA_LICENCA_PREMIO_ID = 48

PERFIS_LICENCA_PREMIO = (
    (2, "SUPLIC"),
    (3, "Atribuidor SUPLIC"),
    (5, "CORSET"),
    (6, "GEVAN"),
    (7, "GEFOP"),
    (8, "GEMOS"),
    (9, "Superintendente"),
    (10, "SGDP"),
    (11, "Desenvolvedor"),
)


def upgrade():
    op.create_table(
        "SGDP_SISTEMA_ACESSOS_PERFIS",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("sistema_id", sa.Integer(), nullable=False),
        sa.Column("nivel_acesso_id", sa.Integer(), nullable=False),
        sa.Column("rotulo", sa.String(length=255), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(), nullable=False),
        sa.Column("criado_em", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["nivel_acesso_id"], ["SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS.id"]),
        sa.ForeignKeyConstraint(["sistema_id"], ["SGDP_SISTEMA_ACESSOS_SISTEMAS.id"]),
        sa.UniqueConstraint(
            "sistema_id",
            "nivel_acesso_id",
            name="UQ_SGDP_SISTEMA_ACESSOS_PERFIS_SISTEMA_NIVEL",
        ),
    )

    agora = datetime.now()
    perfis = sa.table(
        "SGDP_SISTEMA_ACESSOS_PERFIS",
        sa.column("sistema_id", sa.Integer),
        sa.column("nivel_acesso_id", sa.Integer),
        sa.column("rotulo", sa.String),
        sa.column("atualizado_em", sa.DateTime),
        sa.column("criado_em", sa.DateTime),
    )
    op.bulk_insert(
        perfis,
        [
            {
                "sistema_id": SISTEMA_LICENCA_PREMIO_ID,
                "nivel_acesso_id": nivel_acesso_id,
                "rotulo": rotulo,
                "atualizado_em": agora,
                "criado_em": agora,
            }
            for nivel_acesso_id, rotulo in PERFIS_LICENCA_PREMIO
        ],
    )


def downgrade():
    op.drop_table("SGDP_SISTEMA_ACESSOS_PERFIS")
