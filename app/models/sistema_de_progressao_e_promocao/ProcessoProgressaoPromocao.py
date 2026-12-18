# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_progressao_e_promocao.PessoaExterna import (
        PessoaExternaProgressaoPromocao,
    )
    from app.models.sistema_de_progressao_e_promocao.PromocaoVertical import (
        PromocaoVertical,
    )
    from app.models.sistema_de_progressao_e_promocao.ProgressaoHorizontal import (
        ProgressaoHorizontalMagisterio,
    )
    from app.models.sistema_de_progressao_e_promocao.ParecerProcesso import (
        ParecerProcessoProgressaoPromocao,
    )

# =================================================================================================================================================================
# Model de Processo (espelhando ProcessoPromove: processo + vinculo_id + suporte a pessoa externa)
# =================================================================================================================================================================


class ProcessoProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS"

    id: Mapped[int] = mapped_column(primary_key=True)
    processo: Mapped[str] = mapped_column(String(25), index=True)
    vinculo_id: Mapped[Optional[int]] = mapped_column(
        db.ForeignKey("SGDP_VINCULOS.id"), nullable=True, index=True
    )
    pessoa_externa_id: Mapped[Optional[int]] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS.id"),
        nullable=True,
        index=True,
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        default=datetime.now, onupdate=datetime.now
    )
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    # Relacionamentos
    vinculo: Mapped[Optional["Vinculo"]] = db.relationship(
        "Vinculo", back_populates="processos_progressao_promocao"
    )
    pessoa_externa: Mapped[Optional["PessoaExternaProgressaoPromocao"]] = db.relationship(
        "PessoaExternaProgressaoPromocao", back_populates="processos"
    )
    promocoes_verticais: Mapped[List["PromocaoVertical"]] = db.relationship(
        "PromocaoVertical", back_populates="processo_ref", cascade="all, delete-orphan"
    )
    progressoes_horizontais: Mapped[List["ProgressaoHorizontalMagisterio"]] = db.relationship(
        "ProgressaoHorizontalMagisterio",
        back_populates="processo_ref",
        cascade="all, delete-orphan",
    )
    parecer: Mapped[Optional["ParecerProcessoProgressaoPromocao"]] = db.relationship(
        "ParecerProcessoProgressaoPromocao",
        back_populates="processo_ref",
        uselist=False,
        cascade="all, delete-orphan",
    )
