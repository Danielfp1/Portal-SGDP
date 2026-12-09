# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class RevisaoComparativo(db.Model):
    """Alerta do comparativo Grupo Gestor × Folha marcado como revisado numa competência.

    A revisão vale para a `impressao` do alerta (SHA-256 dos dados que o motivaram). Se a folha mudar, a impressão muda
    e o alerta volta. Desfazer não apaga: preenche desfeita_em/desfeita_por. Uma revisão ativa por (ano, mes, impressao)
    é garantida no service (o módulo não usa índice filtrado).
    """

    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_REVISOES_COMPARATIVO"
    __table_args__ = (
        CheckConstraint("mes BETWEEN 1 AND 12", name="CK_FCGRAT_REVISAO_COMPARATIVO_MES"),
        CheckConstraint("desfeita_em IS NULL OR desfeita_por IS NOT NULL", name="CK_FCGRAT_REVISAO_COMPARATIVO_DESFEITA"),
        Index("IX_FCGRAT_REVISAO_COMPARATIVO_IMPRESSAO", "ano", "mes", "impressao"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # Identificador da revisão.
    ano: Mapped[int] = mapped_column(SmallInteger)  # Ano da competência.
    mes: Mapped[int] = mapped_column(SmallInteger)  # Mês da competência.
    codigo: Mapped[str] = mapped_column(String(40))  # Código da ocorrência (ex.: SUBSTITUICAO_AUSENTE).
    cpf: Mapped[str] = mapped_column(String(11))  # CPF do alerta (somente dígitos).
    vinculo_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_VINCULOS.id", name="FK_FCGRAT_REVISAO_COMPARATIVO_VINCULO"))  # Vínculo do alerta, quando houver.
    concessao_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES.id", name="FK_FCGRAT_REVISAO_COMPARATIVO_CONCESSAO"))  # Concessão do alerta, quando houver.
    impressao: Mapped[str] = mapped_column(String(64))  # SHA-256 (hex) dos dados que motivaram o alerta.
    observacao: Mapped[str | None] = mapped_column(Unicode(500))  # Observação opcional de quem revisou.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_REVISAO_COMPARATIVO_USUARIO"))  # Quem revisou.
    revisado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Quando revisou.
    desfeita_em: Mapped[datetime | None] = mapped_column(DATETIME2)  # Quando a revisão foi desfeita (nulo = ativa).
    desfeita_por: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_REVISAO_COMPARATIVO_DESFEITA_POR"))  # Quem desfez.
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data de criação.
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)  # Data de atualização.
