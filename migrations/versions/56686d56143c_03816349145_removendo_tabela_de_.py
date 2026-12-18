"""[03816349145] Removendo tabela de historico de faltas + tabelas sistema_de_progressao_e_promocao

Revision ID: 56686d56143c
Revises: 5dcccf2fa8c2
Create Date: 2026-12-10 17:24:05.383145

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql

# revision identifiers, used by Alembic.
revision = '56686d56143c'
down_revision = '5dcccf2fa8c2'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO'):
        op.drop_table('SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO')

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('cpf', sa.String(length=14), nullable=False),
            sa.Column('nome', sa.String(length=255), nullable=False),
            sa.Column('vinculo_numero', sa.String(length=30), nullable=True),
            sa.Column('cargo', sa.String(length=150), nullable=True),
            sa.Column('nivel_salarial', sa.String(length=20), nullable=True),
            sa.Column('observacao', sa.String(length=500), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['usuario_id'], ['SGDP_SISTEMA_ACESSOS_USUARIOS.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS_cpf'),
                ['cpf'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('processo', sa.String(length=25), nullable=False),
            sa.Column('vinculo_id', sa.Integer(), nullable=True),
            sa.Column('pessoa_externa_id', sa.Integer(), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['pessoa_externa_id'], ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS.id']),
            sa.ForeignKeyConstraint(['vinculo_id'], ['SGDP_VINCULOS.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS_pessoa_externa_id'),
                ['pessoa_externa_id'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS_processo'),
                ['processo'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS_vinculo_id'),
                ['vinculo_id'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('processo_id', sa.Integer(), nullable=False),
            sa.Column('cargo_atual', sa.String(length=120), nullable=True),
            sa.Column('nivel_atual', sa.String(length=20), nullable=True),
            sa.Column('novo_nivel', sa.String(length=20), nullable=True),
            sa.Column('vencimento_atual', sa.Float(), nullable=True),
            sa.Column('novo_vencimento', sa.Float(), nullable=True),
            sa.Column('data_ultima_progressao', sa.Date(), nullable=True),
            sa.Column('data_direito', sa.Date(), nullable=True),
            sa.Column('impedido', sa.Boolean(), server_default=sa.text('0'), nullable=False),
            sa.Column('motivo_impedimento', sa.String(length=255), nullable=True),
            sa.Column('portaria', sa.String(length=50), nullable=True),
            sa.Column('processo_portaria', sa.String(length=30), nullable=True),
            sa.Column('data_portaria', sa.Date(), nullable=True),
            sa.Column('status', sa.String(length=50), nullable=False),
            sa.Column('observacao', sa.String(length=500), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('usuario_origem', sa.String(length=120), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['processo_id'], ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS.id']),
            sa.ForeignKeyConstraint(['usuario_id'], ['SGDP_SISTEMA_ACESSOS_USUARIOS.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS_processo_id'),
                ['processo_id'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('processo_id', sa.Integer(), nullable=False),
            sa.Column('cargo_atual', sa.String(length=120), nullable=True),
            sa.Column('nivel_atual', sa.String(length=20), nullable=True),
            sa.Column('novo_cargo', sa.String(length=120), nullable=True),
            sa.Column('novo_nivel', sa.String(length=20), nullable=True),
            sa.Column('vencimento_atual', sa.Float(), nullable=True),
            sa.Column('novo_vencimento', sa.Float(), nullable=True),
            sa.Column('titulacao', sa.String(length=100), nullable=True),
            sa.Column('data_ultima_promocao', sa.Date(), nullable=True),
            sa.Column('portaria', sa.String(length=50), nullable=True),
            sa.Column('processo_portaria', sa.String(length=30), nullable=True),
            sa.Column('data_portaria', sa.Date(), nullable=True),
            sa.Column('status', sa.String(length=50), nullable=False),
            sa.Column('observacao', sa.String(length=500), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('usuario_origem', sa.String(length=120), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['processo_id'], ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS.id']),
            sa.ForeignKeyConstraint(['usuario_id'], ['SGDP_SISTEMA_ACESSOS_USUARIOS.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS_processo_id'),
                ['processo_id'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('codigo_ies', sa.Integer(), nullable=False),
            sa.Column('sigla', sa.String(length=60), nullable=True),
            sa.Column('nome', sa.String(length=300), nullable=False),
            sa.Column('uf', sa.String(length=10), nullable=True),
            sa.Column('municipio', sa.String(length=150), nullable=True),
            sa.Column('organizacao_academica', sa.String(length=120), nullable=True),
            sa.Column('tipo_credenciamento', sa.String(length=150), nullable=True),
            sa.Column('categoria', sa.String(length=80), nullable=True),
            sa.Column('categoria_administrativa', sa.String(length=150), nullable=True),
            sa.Column('situacao', sa.String(length=60), nullable=True),
            sa.Column('data_ato_criacao', sa.Date(), nullable=True),
            sa.Column('data_descredenciamento', sa.Date(), nullable=True),
            sa.Column('url_emec', sa.String(length=300), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC_codigo_ies'),
                ['codigo_ies'],
                unique=True,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC_nome'),
                ['nome'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC_sigla'),
                ['sigla'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC_situacao'),
                ['situacao'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC_uf'),
                ['uf'],
                unique=False,
            )


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROGRESSOES_HORIZONTAIS')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS')

    if not inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO'):
        op.create_table(
            'SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO',
            sa.Column('id', sa.INTEGER(), sa.Identity(always=False, start=1, increment=1), autoincrement=True, nullable=False),
            sa.Column('coordenacao_regional_id', sa.INTEGER(), autoincrement=False, nullable=False),
            sa.Column('mes_referencia', sa.VARCHAR(length=10, collation='SQL_Latin1_General_CP1_CI_AI'), autoincrement=False, nullable=False),
            sa.Column('primeiro_registro', mssql.BIT(), server_default=sa.text('((0))'), autoincrement=False, nullable=False),
            sa.Column('atraso', sa.VARCHAR(length=10, collation='SQL_Latin1_General_CP1_CI_AI'), server_default=sa.text("('**:**')"), autoincrement=False, nullable=False),
            sa.Column('falta', sa.INTEGER(), autoincrement=False, nullable=False),
            sa.Column('num_servidores', sa.INTEGER(), autoincrement=False, nullable=False),
            sa.Column('criado_em', sa.DATETIME(), autoincrement=False, nullable=False),
            sa.Column('atualizado_em', sa.DATETIME(), autoincrement=False, nullable=False),
            sa.Column('num_servidores_atraso', sa.INTEGER(), autoincrement=False, nullable=False),
            sa.Column('num_servidores_falta', sa.INTEGER(), autoincrement=False, nullable=False),
            sa.ForeignKeyConstraint(['coordenacao_regional_id'], ['SGDP_COORDENACOES_REGIONAIS.id'], name='FK__SGDP_SIST__coord__77809FC6'),
            sa.PrimaryKeyConstraint('id', name='PK__SGDP_SIS__3213E83F0E96028F'),
        )
