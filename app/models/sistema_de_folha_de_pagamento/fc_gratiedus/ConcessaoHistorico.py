from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Concessao import Concessao


class ConcessaoHistorico(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES_HISTORICO"
    __table_args__ = (
        Index("IX_FCGRAT_CONCESSAO_HISTORICO_DATA", "concessao_id", "criado_em", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # Identificador do registro.
    concessao_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES.id", name="FK_FCGRAT_CONCESSAO_HIST_CONCESSAO"))  # Concessão.
    acao: Mapped[str] = mapped_column(String(20))  # Ação realizada.
    antes: Mapped[str | None] = mapped_column(NVARCHAR(None))  # Estado anterior.
    depois: Mapped[str] = mapped_column(NVARCHAR(None))  # Estado posterior.
    justificativa: Mapped[str | None] = mapped_column(Unicode(500))  # Justificativa.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_CONCESSAO_HIST_USUARIO"))  # Usuário responsável.
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data de criação.
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)  # Data de atualização.

    concessao: Mapped["Concessao"] = relationship(back_populates="historico")
