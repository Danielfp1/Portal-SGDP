# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_progressao_e_promocao.ProcessoProgressaoPromocao import (
        ProcessoProgressaoPromocao,
    )

# =================================================================================================================================================================
# Model de Promoção (Progressão Vertical — Art. 75 da Lei nº 13.909/2001, redação Lei nº 23.068/2024)
# =================================================================================================================================================================


class PromocaoVertical(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROMOCOES_VERTICAIS"

    id: Mapped[int] = mapped_column(primary_key=True)
    processo_id: Mapped[int] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS.id"), index=True
    )
    cargo_atual: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    nivel_atual: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    novo_cargo: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    novo_nivel: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    vencimento_atual: Mapped[Optional[float]] = mapped_column(nullable=True)
    novo_vencimento: Mapped[Optional[float]] = mapped_column(nullable=True)
    titulacao: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    orgao_expedidor: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    data_conclusao: Mapped[Optional[date]] = mapped_column(nullable=True)
    carga_horaria: Mapped[Optional[float]] = mapped_column(nullable=True)
    codigo_ies_emec: Mapped[Optional[int]] = mapped_column(nullable=True)
    data_ultima_promocao: Mapped[Optional[date]] = mapped_column(nullable=True)
    portaria: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    processo_portaria: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    data_portaria: Mapped[Optional[date]] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="VINCULADO")
    observacao: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"), nullable=True
    )
    usuario_origem: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    atualizado_em: Mapped[datetime] = mapped_column(
        default=datetime.now, onupdate=datetime.now
    )
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    # Relacionamentos
    processo_ref: Mapped["ProcessoProgressaoPromocao"] = db.relationship(
        "ProcessoProgressaoPromocao", back_populates="promocoes_verticais"
    )
    usuario: Mapped[Optional["Usuario"]] = db.relationship("Usuario")
