# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Simbolo import Simbolo
    from .Valor import Valor
    from .RubricaComponente import RubricaComponente


class Componente(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_COMPONENTES"
    __table_args__ = (
        UniqueConstraint("simbolo_id", "tipo", name="UQ_FCGRAT_COMPONENTES_SIMBOLO_ID_TIPO"),
        CheckConstraint("tipo IN ('UNICO', 'FIXO', 'VAR1', 'VAR2', 'VAR3')", name="CK_FCGRAT_COMPONENTES_TIPO"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    simbolo_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS.id", name="FK_FCGRAT_COMPONENTES_SIMBOLO"))
    tipo: Mapped[str] = mapped_column(String(10))
    codigo_rhnet: Mapped[int | None] = mapped_column(Integer)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_COMPONENTES_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    simbolo: Mapped["Simbolo"] = relationship(back_populates="componentes")
    valores: Mapped[list["Valor"]] = relationship(back_populates="componente")
    rubricas: Mapped[list["RubricaComponente"]] = relationship(back_populates="componente")
