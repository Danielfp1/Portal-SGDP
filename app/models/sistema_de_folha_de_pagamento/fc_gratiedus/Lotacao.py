# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String, Unicode, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class Lotacao(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_LOTACOES"
    __table_args__ = (
        UniqueConstraint("nome", name="UQ_FCGRAT_LOTACOES_NOME"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sigla: Mapped[str | None] = mapped_column(String(20))
    nome: Mapped[str] = mapped_column(Unicode(200))
    unidade_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_UNIDADES.id", name="FK_FCGRAT_LOTACOES_UNIDADE"))
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_LOTACOES_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)
