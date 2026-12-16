"""[03816349145] Alteracao no nome e tamanho da tabela + ocorrencias externas e pareceres progressao/promocao

Revision ID: 92fe6bda4f78
Revises: 52a3a4e98eb8
Create Date: 2026-12-14 11:09:46.567099

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '92fe6bda4f78'
down_revision = '52a3a4e98eb8'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE'):
        op.create_table(
            'SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('data_limite', sa.String(length=20), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO'):
        op.drop_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO')

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pessoa_externa_id', sa.Integer(), nullable=False),
            sa.Column('grupo_de_ocorrencia', sa.String(length=100), nullable=False),
            sa.Column('tipo_de_ocorrencia', sa.String(length=255), nullable=False),
            sa.Column('data_de_inicio', sa.Date(), nullable=False),
            sa.Column('data_de_termino', sa.Date(), nullable=True),
            sa.Column('data_de_invalidacao', sa.Date(), nullable=True),
            sa.Column('conta_afastamento_manual', sa.Boolean(), nullable=True),
            sa.Column('observacao', sa.String(length=500), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(
                ['pessoa_externa_id'],
                ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS.id'],
                ondelete='CASCADE',
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS_pessoa_externa_id'),
                ['pessoa_externa_id'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('processo_id', sa.Integer(), nullable=False),
            sa.Column('processo', sa.String(length=25), nullable=False),
            sa.Column('modalidade', sa.String(length=20), nullable=True),
            sa.Column('resultado', sa.String(length=25), nullable=True),
            sa.Column('id_serie', sa.String(length=15), nullable=True),
            sa.Column('numero_parecer', sa.String(length=30), nullable=True),
            sa.Column('ano_parecer', sa.String(length=10), nullable=True),
            sa.Column('dados_json', sa.Text(), nullable=False),
            sa.Column('apto_lote', sa.Boolean(), nullable=False),
            sa.Column('status', sa.String(length=25), nullable=False),
            sa.Column('documento_sei', sa.String(length=40), nullable=True),
            sa.Column('link_acesso_sei', sa.Text(), nullable=True),
            sa.Column('ultimo_erro', sa.Text(), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('gerado_por_usuario_id', sa.Integer(), nullable=True),
            sa.Column('gerado_em', sa.DateTime(), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(
                ['processo_id'],
                ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS.id'],
                ondelete='CASCADE',
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES', schema=None) as batch_op:
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES_processo'),
                ['processo'],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES_processo_id'),
                ['processo_id'],
                unique=True,
            )
            batch_op.create_index(
                batch_op.f('ix_SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES_status'),
                ['status'],
                unique=False,
            )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('tipo', sa.Unicode(length=20), nullable=False),
            sa.Column('numero_portaria', sa.Unicode(length=50), nullable=True),
            sa.Column('processo_sei', sa.Unicode(length=40), nullable=False),
            sa.Column('id_unidade_sei', sa.Unicode(length=20), nullable=False),
            sa.Column('data_efeitos', sa.Unicode(length=80), nullable=False),
            sa.Column('qtd_servidores', sa.Integer(), nullable=False),
            sa.Column('documento_sei', sa.Unicode(length=40), nullable=True),
            sa.Column('link_acesso_sei', sa.Unicode(length=500), nullable=True),
            sa.Column('status', sa.Unicode(length=30), nullable=False),
            sa.Column('ultimo_erro', sa.UnicodeText(), nullable=True),
            sa.Column('usuario_id', sa.Integer(), nullable=True),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('portaria_id', sa.Integer(), nullable=False),
            sa.Column('processo_id', sa.Integer(), nullable=False),
            sa.Column('tipo', sa.Unicode(length=20), nullable=False),
            sa.Column('cpf_mascarado', sa.Unicode(length=25), nullable=True),
            sa.Column('vinculo_numero', sa.Unicode(length=40), nullable=True),
            sa.Column('nome', sa.Unicode(length=250), nullable=True),
            sa.Column('processo', sa.Unicode(length=40), nullable=True),
            sa.Column('classe_atual', sa.Unicode(length=15), nullable=True),
            sa.Column('classe_destino', sa.Unicode(length=15), nullable=True),
            sa.Column('nivel_atual', sa.Unicode(length=15), nullable=True),
            sa.Column('nivel_destino', sa.Unicode(length=15), nullable=True),
            sa.Column('criado_em', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['portaria_id'], ['SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS', schema=None) as batch_op:
            batch_op.create_index('IX_PORTARIA_ITENS_PROC_TIPO', ['processo_id', 'tipo'], unique=False)

    if not inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_ASSINATURAS_PARECER'):
        op.create_table(
            'SGDP_SISTEMA_PROGRESSAO_PROMOCAO_ASSINATURAS_PARECER',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('tipo', sa.Unicode(length=30), nullable=False),
            sa.Column('nome', sa.Unicode(length=200), nullable=False),
            sa.Column('cargo', sa.Unicode(length=200), nullable=False),
            sa.Column('ordem', sa.Integer(), nullable=False),
            sa.Column('atualizado_em', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC'):
        cols_emec = {c['name'] for c in inspector.get_columns('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC')}
        novas_cols_emec = (
            ('CODIGO_MUNICIPIO_IBGE', sa.Integer()),
            ('FILANTROPICA', sa.String(length=50)),
            ('SITUACAO_IES', sa.String(length=50)),
            ('CATEGORIA_DA_IES', sa.String(length=50)),
            ('COMUNITARIA', sa.String(length=50)),
            ('CONFESSIONAL', sa.String(length=50)),
            ('CODIGO_DA_IES', sa.Integer()),
            ('NOME_DA_IES', sa.String(length=128)),
        )
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC', schema=None) as batch_op:
            for col_name, col_type in novas_cols_emec:
                if col_name not in cols_emec:
                    batch_op.add_column(sa.Column(col_name, col_type, nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC'):
        cols_emec = {c['name'] for c in inspector.get_columns('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC')}
        with op.batch_alter_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC', schema=None) as batch_op:
            for col_name in (
                'NOME_DA_IES', 'CODIGO_DA_IES', 'CONFESSIONAL', 'COMUNITARIA',
                'CATEGORIA_DA_IES', 'SITUACAO_IES', 'FILANTROPICA', 'CODIGO_MUNICIPIO_IBGE',
            ):
                if col_name in cols_emec:
                    batch_op.drop_column(col_name)

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_ASSINATURAS_PARECER'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_ASSINATURAS_PARECER')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES')

    if inspector.has_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS'):
        op.drop_table('SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS')

    if not inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO'):
        op.create_table(
            'SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO',
            sa.Column('id', sa.INTEGER(), sa.Identity(always=False, start=1, increment=1), autoincrement=True, nullable=False),
            sa.Column('mes_ano', sa.VARCHAR(length=10, collation='SQL_Latin1_General_CP1_CI_AI'), autoincrement=False, nullable=False),
            sa.Column('criado_em', sa.DATETIME(), autoincrement=False, nullable=False),
            sa.Column('atualizado_em', sa.DATETIME(), autoincrement=False, nullable=False),
            sa.PrimaryKeyConstraint('id', name='PK__SGDP_SIS__3213E83F271498F6'),
        )

    if inspector.has_table('SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE'):
        op.drop_table('SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE')
