# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Unicode, UniqueConstraint
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Componente import Componente


class Simbolo(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS"
    __table_args__ = (
        UniqueConstraint("codigo", name="UQ_FCGRAT_SIMBOLOS_CODIGO"),
        CheckConstraint("natureza IN ('FC', 'GRAT', 'ADICIONAL', 'AUXILIO')", name="CK_FCGRAT_SIMBOLOS_NATUREZA"),
        CheckConstraint("grupo IN ('GRUPO_GESTOR', 'REDE_GESTAO', 'FC_GRATIEDU')", name="CK_FCGRAT_SIMBOLOS_GRUPO"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40))
    nome: Mapped[str] = mapped_column(Unicode(200))
    natureza: Mapped[str] = mapped_column(String(10))
    grupo: Mapped[str] = mapped_column(String(20))
    familia: Mapped[str] = mapped_column(String(60))
    base_legal: Mapped[str | None] = mapped_column(Unicode(300))
    cargo_grupo_gestor: Mapped[str | None] = mapped_column(String(40))
    simbolo_par_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS.id", name="FK_FCGRAT_SIMBOLOS_SIMBOLO_PAR"))
    confere_valor: Mapped[bool] = mapped_column(Boolean, default=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    observacao: Mapped[str | None] = mapped_column(Unicode(500))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_SIMBOLOS_USUARIO"))
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)

    componentes: Mapped[list["Componente"]] = relationship(back_populates="simbolo")
