# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime

from sqlalchemy import ForeignKey, Index, Integer, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class Historico(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_HISTORICO"
    __table_args__ = (
        Index("IX_FCGRAT_HISTORICO_ENTIDADE_ENTIDADE_ID", "entidade", "entidade_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    entidade: Mapped[str] = mapped_column(String(40))
    entidade_id: Mapped[int] = mapped_column(Integer)
    acao: Mapped[str] = mapped_column(String(20))
    antes: Mapped[str | None] = mapped_column(NVARCHAR(None))
    depois: Mapped[str | None] = mapped_column(NVARCHAR(None))
    justificativa: Mapped[str | None] = mapped_column(Unicode(500))
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_HISTORICO_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)
