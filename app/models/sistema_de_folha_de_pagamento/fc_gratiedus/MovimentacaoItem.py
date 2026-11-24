# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Movimentacao import Movimentacao


class MovimentacaoItem(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_MOVIMENTACOES_ITENS"
    __table_args__ = (
        CheckConstraint("operacao IN ('EXTINGUIR', 'CRIAR')", name="CK_FCGRAT_MOVIMENTACOES_ITENS_OPERACAO"),
        CheckConstraint("quantidade > 0", name="CK_FCGRAT_MOVIMENTACOES_ITENS_QUANTIDADE"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    movimentacao_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_MOVIMENTACOES.id", name="FK_FCGRAT_MOVIMENTACOES_ITENS_MOVIMENTACAO"))
    simbolo_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS.id", name="FK_FCGRAT_MOVIMENTACOES_ITENS_SIMBOLO"))
    operacao: Mapped[str] = mapped_column(String(10))
    quantidade: Mapped[int] = mapped_column(Integer)
    valor_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    localidade: Mapped[str | None] = mapped_column(Unicode(150))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_MOVIMENTACOES_ITENS_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    movimentacao: Mapped["Movimentacao"] = relationship(back_populates="itens")
