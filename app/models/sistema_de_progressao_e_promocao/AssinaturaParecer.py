# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import datetime

from sqlalchemy import DateTime, Integer, NVARCHAR, text
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

# =================================================================================================================================================================
# Model de Assinaturas Editáveis do Parecer Técnico CPEFM e Titular da Pasta
# =================================================================================================================================================================


class AssinaturaParecerProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_ASSINATURAS_PARECER"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(NVARCHAR(30), nullable=False)
    nome: Mapped[str] = mapped_column(NVARCHAR(200), nullable=False)
    cargo: Mapped[str] = mapped_column(NVARCHAR(200), nullable=False)
    ordem: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
        server_default=text("GETDATE()"),
    )
