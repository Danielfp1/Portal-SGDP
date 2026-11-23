from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Concessao import Concessao


class ConcessaoAto(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES_ATOS"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('DESIGNACAO', 'RECONDUCAO', 'PRORROGACAO', 'MUDANCA_LOTACAO', 'MUDANCA_SIMBOLO', 'DISPENSA')",
            name="CK_FCGRAT_CONCESSAO_ATO_TIPO",
        ),
        Index("IX_FCGRAT_CONCESSAO_ATO_EFEITO", "concessao_id", "a_partir_de"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # Identificador do ato.
    concessao_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES.id", name="FK_FCGRAT_CONCESSAO_ATO_CONCESSAO"))  # Concessão do ato.
    tipo: Mapped[str] = mapped_column(String(20))  # Tipo do ato.
    numero_portaria: Mapped[str] = mapped_column(Unicode(60))  # Número da portaria.
    data_portaria: Mapped[date] = mapped_column(Date)  # Data da portaria.
    a_partir_de: Mapped[date] = mapped_column(Date)  # Data de efeito do ato.
    processo_sei: Mapped[str | None] = mapped_column(String(30))  # Processo SEI.
    observacao: Mapped[str | None] = mapped_column(Unicode(1000))  # Observação.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_CONCESSAO_ATO_USUARIO"))  # Usuário responsável.
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data de criação.
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)  # Data de atualização.

    concessao: Mapped["Concessao"] = relationship(back_populates="atos")
