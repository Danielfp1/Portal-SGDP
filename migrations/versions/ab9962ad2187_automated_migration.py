"""FC/GRAT: tipo de vínculo COMISSIONADO + CH Matriz Histórico + CargaHorariaReferencia rub_dif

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
COLLATION = "SQL_Latin1_General_CP1_CI_AI"
RESTRICOES = (
    ("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES", "CK_FCGRAT_CONCESSAO_VINCULO"),
    ("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SUBSTITUICOES", "CK_FCGRAT_SUBSTITUICAO_VINCULO"),
)
TIPOS_NOVOS = "tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO', 'COMISSIONADO')"
TIPOS_ANTIGOS = "tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO')"

TABELA_CH_REF = "SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS"
COLUNAS_RUB_DIF = ("rub_dif_ef_enc", "rub_dif_ef_sem_enc", "rub_dif_ct")


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. FC/GRAT: tipo_vinculo VARCHAR(10) -> VARCHAR(15) + CHECK COMISSIONADO
    for tabela, restricao in RESTRICOES:
        op.drop_constraint(restricao, tabela, type_="check")
        op.alter_column(
            tabela, "tipo_vinculo",
            existing_type=sa.String(length=10, collation=COLLATION),
            type_=sa.String(length=15, collation=COLLATION),
            existing_nullable=False,
        )
        op.create_check_constraint(restricao, tabela, TIPOS_NOVOS)

    # 2. CargaHorariaReferencia: adiciona colunas rub_dif_* (idempotente caso já existam no banco)
    if inspector.has_table(TABELA_CH_REF):
        cols_existentes = {c["name"] for c in inspector.get_columns(TABELA_CH_REF)}
        with op.batch_alter_table(TABELA_CH_REF, schema=None) as batch_op:
            for col in COLUNAS_RUB_DIF:
                if col not in cols_existentes:
                    batch_op.add_column(sa.Column(col, sa.Float(), nullable=True))

    # 3. CHMatrizHistorico: cria as 3 tabelas se ainda não existirem no banco
    if not inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS"):
        op.create_table(
            "SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS",
            sa.Column("data_referencia", sa.Date(), nullable=False),
            sa.Column("ano", sa.Integer(), nullable=False),
            sa.Column("mes", sa.Integer(), nullable=False),
            sa.Column("sequencia", sa.Integer(), nullable=False),
            sa.Column("arquivo_nome", sa.String(length=255), nullable=False),
            sa.Column("tamanho_bytes", sa.Integer(), nullable=True),
            sa.Column("total_linhas_excel", sa.Integer(), nullable=False),
            sa.Column("total_pares_vinculo_unidade", sa.Integer(), nullable=False),
            sa.Column("processado_em", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("data_referencia"),
        )
        with op.batch_alter_table("SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS_ano"), ["ano"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS_mes"), ["mes"], unique=False)

    if not inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_ALTERACOES"):
        op.create_table(
            "SGDP_CH_MATRIZ_HISTORICO_ALTERACOES",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ano", sa.Integer(), nullable=False),
            sa.Column("vinculo_id", sa.Integer(), nullable=False),
            sa.Column("unidade_id", sa.Integer(), nullable=False),
            sa.Column("funcao_id", sa.Integer(), nullable=True),
            sa.Column("data_inicio_vigencia", sa.Date(), nullable=False),
            sa.Column("data_fim_vigencia", sa.Date(), nullable=False),
            sa.Column("qtd_dias_snapshots", sa.Integer(), nullable=False),
            sa.Column("tipo_alteracao", sa.String(length=40), nullable=False),
            sa.Column("ch_doc_int", sa.Float(), nullable=False),
            sa.Column("ch_doc_parc", sa.Float(), nullable=False),
            sa.Column("ch_adm_int", sa.Float(), nullable=False),
            sa.Column("ch_adm_sem_gdpi", sa.Float(), nullable=False),
            sa.Column("ch_comp_gdpi", sa.Float(), nullable=False),
            sa.Column("ch_comp_outro", sa.Float(), nullable=False),
            sa.Column("ch_semanal_total", sa.Float(), nullable=False),
            sa.Column("ch_matriz_total", sa.Float(), nullable=False),
            sa.Column("atua_integral", sa.Boolean(), nullable=False),
            sa.Column("professor", sa.String(length=5), nullable=True),
            sa.Column("nm_tipo_gdpi", sa.String(length=100), nullable=True),
            sa.Column("tipo_relatorio_agrupado", sa.String(length=100), nullable=True),
            sa.Column("data_inicio_modulacao", sa.Date(), nullable=True),
            sa.Column("data_termino_modulacao", sa.Date(), nullable=True),
            sa.Column("arquivo_origem_inicio", sa.String(length=255), nullable=True),
            sa.Column("arquivo_origem_fim", sa.String(length=255), nullable=True),
            sa.Column("atualizado_em", sa.DateTime(), nullable=False),
            sa.Column("criado_em", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["funcao_id"], ["SGDP_FUNCOES.id"]),
            sa.ForeignKeyConstraint(["unidade_id"], ["SGDP_UNIDADES.id"]),
            sa.ForeignKeyConstraint(["vinculo_id"], ["SGDP_VINCULOS.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("SGDP_CH_MATRIZ_HISTORICO_ALTERACOES", schema=None) as batch_op:
            batch_op.create_index("idx_chm_hist_alt_un", ["ano", "unidade_id", "data_inicio_vigencia"], unique=False)
            batch_op.create_index("idx_chm_hist_alt_vinc", ["ano", "vinculo_id", "data_inicio_vigencia"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ALTERACOES_ano"), ["ano"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ALTERACOES_data_fim_vigencia"), ["data_fim_vigencia"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ALTERACOES_data_inicio_vigencia"), ["data_inicio_vigencia"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ALTERACOES_unidade_id"), ["unidade_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_ALTERACOES_vinculo_id"), ["vinculo_id"], unique=False)

    if not inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_MENSAL"):
        op.create_table(
            "SGDP_CH_MATRIZ_HISTORICO_MENSAL",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("referencia_id", sa.Integer(), nullable=True),
            sa.Column("ano", sa.Integer(), nullable=False),
            sa.Column("mes", sa.Integer(), nullable=False),
            sa.Column("vinculo_id", sa.Integer(), nullable=False),
            sa.Column("unidade_id", sa.Integer(), nullable=False),
            sa.Column("funcao_id", sa.Integer(), nullable=True),
            sa.Column("dias_ativos_mes", sa.Integer(), nullable=False),
            sa.Column("total_dias_mes", sa.Integer(), nullable=False),
            sa.Column("peso_dias_mes", sa.Float(), nullable=False),
            sa.Column("ch_doc_int", sa.Float(), nullable=False),
            sa.Column("ch_doc_parc", sa.Float(), nullable=False),
            sa.Column("ch_adm_int", sa.Float(), nullable=False),
            sa.Column("ch_adm_sem_gdpi", sa.Float(), nullable=False),
            sa.Column("ch_comp_gdpi", sa.Float(), nullable=False),
            sa.Column("ch_comp_outro", sa.Float(), nullable=False),
            sa.Column("ch_semanal_media", sa.Float(), nullable=False),
            sa.Column("ch_matriz_media", sa.Float(), nullable=False),
            sa.Column("qtd_alteracoes_mes", sa.Integer(), nullable=False),
            sa.Column("atua_integral", sa.Boolean(), nullable=False),
            sa.Column("professor", sa.String(length=5), nullable=True),
            sa.Column("nm_tipo_gdpi", sa.String(length=100), nullable=True),
            sa.Column("tipo_relatorio_agrupado", sa.String(length=100), nullable=True),
            sa.Column("primeira_data_mes", sa.Date(), nullable=True),
            sa.Column("ultima_data_mes", sa.Date(), nullable=True),
            sa.Column("data_inicio_modulacao", sa.Date(), nullable=True),
            sa.Column("data_termino_modulacao", sa.Date(), nullable=True),
            sa.Column("atualizado_em", sa.DateTime(), nullable=False),
            sa.Column("criado_em", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["funcao_id"], ["SGDP_FUNCOES.id"]),
            sa.ForeignKeyConstraint(["referencia_id"], ["SGDP_REFERENCIAS.id"]),
            sa.ForeignKeyConstraint(["unidade_id"], ["SGDP_UNIDADES.id"]),
            sa.ForeignKeyConstraint(["vinculo_id"], ["SGDP_VINCULOS.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("ano", "mes", "vinculo_id", "unidade_id", name="uq_chm_hist_mensal_key"),
        )
        with op.batch_alter_table("SGDP_CH_MATRIZ_HISTORICO_MENSAL", schema=None) as batch_op:
            batch_op.create_index("idx_chm_hist_mensal_un", ["ano", "mes", "unidade_id", "vinculo_id"], unique=False)
            batch_op.create_index("idx_chm_hist_mensal_vinc", ["vinculo_id", "ano", "mes"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_MENSAL_ano"), ["ano"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_MENSAL_mes"), ["mes"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_MENSAL_referencia_id"), ["referencia_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_MENSAL_unidade_id"), ["unidade_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_SGDP_CH_MATRIZ_HISTORICO_MENSAL_vinculo_id"), ["vinculo_id"], unique=False)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_MENSAL"):
        op.drop_table("SGDP_CH_MATRIZ_HISTORICO_MENSAL")

    if inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_ALTERACOES"):
        op.drop_table("SGDP_CH_MATRIZ_HISTORICO_ALTERACOES")

    if inspector.has_table("SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS"):
        op.drop_table("SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS")

    if inspector.has_table(TABELA_CH_REF):
        cols_existentes = {c["name"] for c in inspector.get_columns(TABELA_CH_REF)}
        with op.batch_alter_table(TABELA_CH_REF, schema=None) as batch_op:
            for col in reversed(COLUNAS_RUB_DIF):
                if col in cols_existentes:
                    batch_op.drop_column(col)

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
