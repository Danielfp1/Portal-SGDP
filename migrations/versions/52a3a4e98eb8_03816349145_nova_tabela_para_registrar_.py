"""[03816349145] Nova tabela para registrar mes/ano + alterações PromocaoVertical

Revision ID: 52a3a4e98eb8
Revises: 56686d56143c
Create Date: 2026-12-14 10:28:36.434020

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '52a3a4e98eb8'
down_revision = '56686d56143c'
branch_labels = None
depends_on = None

TABELA_PROMOCAO = 'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS'
NOVAS_COLUNAS_PROMOCAO = (
    ('orgao_expedidor', sa.String(length=255)),
    ('data_conclusao', sa.Date()),
    ('carga_horaria', sa.Float()),
    ('codigo_ies_emec', sa.Integer()),
)


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO'):
        op.create_table(
            'SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('mes_ano', sa.String(length=10), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if inspector.has_table(TABELA_PROMOCAO):
        cols_existentes = {c['name'] for c in inspector.get_columns(TABELA_PROMOCAO)}
        with op.batch_alter_table(TABELA_PROMOCAO, schema=None) as batch_op:
            batch_op.alter_column(
                'titulacao',
                existing_type=sa.String(length=100),
                type_=sa.String(length=300),
                existing_nullable=True,
            )
            for col_name, col_type in NOVAS_COLUNAS_PROMOCAO:
                if col_name not in cols_existentes:
                    batch_op.add_column(sa.Column(col_name, col_type, nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table(TABELA_PROMOCAO):
        cols_existentes = {c['name'] for c in inspector.get_columns(TABELA_PROMOCAO)}
        with op.batch_alter_table(TABELA_PROMOCAO, schema=None) as batch_op:
            for col_name, _ in reversed(NOVAS_COLUNAS_PROMOCAO):
                if col_name in cols_existentes:
                    batch_op.drop_column(col_name)
            batch_op.alter_column(
                'titulacao',
                existing_type=sa.String(length=300),
                type_=sa.String(length=100),
                existing_nullable=True,
            )

    if inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO'):
        op.drop_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO')
