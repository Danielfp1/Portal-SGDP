# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .MovimentacaoItem import MovimentacaoItem


class Movimentacao(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_MOVIMENTACOES"
    __table_args__ = (
        CheckConstraint("situacao IN ('RASCUNHO', 'CONFIRMADO', 'CANCELADO')", name="CK_FCGRAT_MOVIMENTACOES_SITUACAO"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    processo_sei: Mapped[str] = mapped_column(String(30))
    mes_referencia: Mapped[date] = mapped_column(Date)
    ato: Mapped[str | None] = mapped_column(Unicode(100))
    data_ato: Mapped[date | None] = mapped_column(Date)
    observacao: Mapped[str | None] = mapped_column(Unicode(1000))
    situacao: Mapped[str] = mapped_column(String(12), default="RASCUNHO")
    credito_anterior: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    confirmado_em: Mapped[datetime | None] = mapped_column(DATETIME2)
    confirmado_por_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_MOVIMENTACOES_CONFIRMADO_POR"))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_MOVIMENTACOES_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    itens: Mapped[list["MovimentacaoItem"]] = relationship(back_populates="movimentacao")
