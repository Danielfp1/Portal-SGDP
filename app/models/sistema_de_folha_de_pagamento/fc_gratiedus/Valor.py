# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, SmallInteger, Unicode, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Componente import Componente


class Valor(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_VALORES"
    __table_args__ = (
        UniqueConstraint("componente_id", "tipologia", "vigencia_inicio", name="UQ_FCGRAT_VALORES_COMPONENTE_ID_TIPOLOGIA_VIGENCIA_INICIO"),
        CheckConstraint("valor >= 0", name="CK_FCGRAT_VALORES_VALOR"),
        CheckConstraint("vigencia_fim IS NULL OR vigencia_fim >= vigencia_inicio", name="CK_FCGRAT_VALORES_VIGENCIA"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    componente_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_COMPONENTES.id", name="FK_FCGRAT_VALORES_COMPONENTE"))
    tipologia: Mapped[int | None] = mapped_column(SmallInteger)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    vigencia_inicio: Mapped[date] = mapped_column(Date)
    vigencia_fim: Mapped[date | None] = mapped_column(Date)
    ato_legal: Mapped[str | None] = mapped_column(Unicode(200))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_VALORES_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    componente: Mapped["Componente"] = relationship(back_populates="valores")
