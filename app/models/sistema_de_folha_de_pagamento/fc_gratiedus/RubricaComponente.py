# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Unicode, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Componente import Componente


class RubricaComponente(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_RUBRICAS"
    __table_args__ = (
        UniqueConstraint("rubrica_id", "componente_id", name="UQ_FCGRAT_RUBRICAS_RUBRICA_ID_COMPONENTE_ID"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rubrica_id: Mapped[int] = mapped_column(ForeignKey("SGDP_RUBRICAS.id", name="FK_FCGRAT_RUBRICAS_RUBRICA"))
    componente_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_COMPONENTES.id", name="FK_FCGRAT_RUBRICAS_COMPONENTE"))
    observacao: Mapped[str | None] = mapped_column(Unicode(200))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_RUBRICAS_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    componente: Mapped["Componente"] = relationship(back_populates="rubricas")
