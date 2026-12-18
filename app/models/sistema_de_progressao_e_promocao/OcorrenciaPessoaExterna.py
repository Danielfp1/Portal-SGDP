# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_progressao_e_promocao.PessoaExterna import (
        PessoaExternaProgressaoPromocao,
    )

# =================================================================================================================================================================
# Model de Ocorrência cadastrada manualmente para Vínculo / Pessoa Externa (fora da base SGDP)
# =================================================================================================================================================================


class OcorrenciaPessoaExternaProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_OCORRENCIAS_EXTERNAS"

    id: Mapped[int] = mapped_column(primary_key=True)
    pessoa_externa_id: Mapped[int] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    grupo_de_ocorrencia: Mapped[str] = mapped_column(String(100), nullable=False, default="Afastamento")
    tipo_de_ocorrencia: Mapped[str] = mapped_column(String(255), nullable=False)
    data_de_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_de_termino: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    data_de_invalidacao: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # None = usa regra automática; True = força contagem como afastamento suspensivo; False = não suspende
    conta_afastamento_manual: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    observacao: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(nullable=True)

    atualizado_em: Mapped[datetime] = mapped_column(
        default=datetime.now, onupdate=datetime.now
    )
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    pessoa_externa: Mapped["PessoaExternaProgressaoPromocao"] = db.relationship(
        "PessoaExternaProgressaoPromocao", back_populates="ocorrencias"
    )
