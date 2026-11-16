# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Escola import Escola


class EscolaVaga(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS_VAGAS"
    __table_args__ = (
        UniqueConstraint("escola_id", "cargo", name="UQ_FCGRAT_ESCOLAS_VAGAS_ESCOLA_ID_CARGO"),
        CheckConstraint("quantidade >= 0", name="CK_FCGRAT_ESCOLAS_VAGAS_QUANTIDADE"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    escola_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS.id", name="FK_FCGRAT_ESCOLAS_VAGAS_ESCOLA"))
    cargo: Mapped[str] = mapped_column(String(40))
    quantidade: Mapped[int] = mapped_column(SmallInteger)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_ESCOLAS_VAGAS_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    escola: Mapped["Escola"] = relationship(back_populates="vagas")
