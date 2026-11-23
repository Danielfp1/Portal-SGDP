# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, SmallInteger, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .EscolaVaga import EscolaVaga


class Escola(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS"
    __table_args__ = (
        Index("IX_FCGRAT_ESCOLA_INEP", "inep"),  # Não único: a unicidade do INEP informado é garantida no service.
        CheckConstraint("tipo IN ('COMUM', 'CEPI', 'AGRO', 'FLOR', 'CECA')", name="CK_FCGRAT_ESCOLAS_TIPO"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    inep: Mapped[str | None] = mapped_column(String(8))
    nome: Mapped[str] = mapped_column(Unicode(200))
    municipio: Mapped[str] = mapped_column(Unicode(100))
    cre: Mapped[str] = mapped_column(Unicode(150))
    unidade_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_UNIDADES.id", name="FK_FCGRAT_ESCOLAS_UNIDADE"))
    tipo: Mapped[str] = mapped_column(String(10))
    tipologia: Mapped[int | None] = mapped_column(SmallInteger)
    alunos: Mapped[int | None] = mapped_column(Integer)
    turnos: Mapped[int | None] = mapped_column(SmallInteger)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    observacao: Mapped[str | None] = mapped_column(Unicode(500))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_ESCOLAS_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    vagas: Mapped[list["EscolaVaga"]] = relationship(back_populates="escola")
