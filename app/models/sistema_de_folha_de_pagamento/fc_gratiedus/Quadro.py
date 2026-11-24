# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Unicode, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class Quadro(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_QUADRO"
    __table_args__ = (
        UniqueConstraint("simbolo_id", "localidade", name="UQ_FCGRAT_QUADRO_SIMBOLO_ID_LOCALIDADE"),
        CheckConstraint("vagas_total >= 0", name="CK_FCGRAT_QUADRO_VAGAS_TOTAL"),
        CheckConstraint("vagas_extintas >= 0", name="CK_FCGRAT_QUADRO_VAGAS_EXTINTAS"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    simbolo_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS.id", name="FK_FCGRAT_QUADRO_SIMBOLO"))
    localidade: Mapped[str | None] = mapped_column(Unicode(150))
    vagas_total: Mapped[int] = mapped_column(Integer)
    vagas_extintas: Mapped[int] = mapped_column(Integer, default=0)
    quantitativo_lei: Mapped[int | None] = mapped_column(Integer)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_QUADRO_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)
