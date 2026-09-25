"""Recria SGDP_FERIAS com as colunas na ordem do model e os ids reiniciando em 1

ATENÇÃO: esta migration APAGA todas as linhas de SGDP_FERIAS. Os dados voltam com a
carga completa do buscar_ferias, que percorre os vínculos ativos no RHNet.

Revision ID: 73cfa7efca97
Revises: ec7411b36f22
Create Date: 2026-09-25 11:40:47.848011

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '73cfa7efca97'
down_revision = 'ec7411b36f22'
branch_labels = None
depends_on = None


def upgrade():
    # Apaga a tabela inteira. Nenhuma outra tabela tem chave estrangeira apontando para SGDP_FERIAS
    op.drop_table('SGDP_FERIAS')

    # Recria com as colunas na mesma ordem do model e o id reiniciando em 1
    op.create_table('SGDP_FERIAS',
        sa.Column('id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('vinculo_id', sa.Integer(), nullable=False), # Integer, e não String: a coluna é INT no banco e a chave estrangeira aponta para SGDP_VINCULOS.id
        sa.Column('inicio_aquisitivo', sa.Date(), nullable=False),
        sa.Column('fim_aquisitivo', sa.Date(), nullable=False),
        sa.Column('inicio_gozo', sa.Date(), nullable=True),
        sa.Column('fim_gozo', sa.Date(), nullable=True),
        sa.Column('parcela', sa.Integer(), nullable=False),
        sa.Column('dias', sa.Integer(), nullable=True),
        sa.Column('tipo', sa.String(length=15), nullable=True),
        sa.Column('processo', sa.String(length=15), nullable=True),
        sa.Column('atualizado_em', sa.DateTime(), nullable=False),
        sa.Column('criado_em', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['vinculo_id'], ['SGDP_VINCULOS.id'], ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    # Volta a tabela com a ordem de colunas antiga, em que dias, tipo e processo tinham entrado por ALTER TABLE
    op.drop_table('SGDP_FERIAS')

    op.create_table('SGDP_FERIAS',
        sa.Column('id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('vinculo_id', sa.Integer(), nullable=False),
        sa.Column('inicio_aquisitivo', sa.Date(), nullable=False),
        sa.Column('fim_aquisitivo', sa.Date(), nullable=False),
        sa.Column('inicio_gozo', sa.Date(), nullable=True),
        sa.Column('fim_gozo', sa.Date(), nullable=True),
        sa.Column('parcela', sa.Integer(), nullable=False),
        sa.Column('atualizado_em', sa.DateTime(), nullable=False),
        sa.Column('criado_em', sa.DateTime(), nullable=False),
        sa.Column('dias', sa.Integer(), nullable=True),
        sa.Column('tipo', sa.String(length=15), nullable=True),
        sa.Column('processo', sa.String(length=15), nullable=True),
        sa.ForeignKeyConstraint(['vinculo_id'], ['SGDP_VINCULOS.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
