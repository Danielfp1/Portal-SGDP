# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_progressao_e_promocao.ProcessoProgressaoPromocao import (
        ProcessoProgressaoPromocao,
    )

# =================================================================================================================================================================
# Model de Parecer Técnico CPEFM salvo por vínculo/processo (suporta análise individual e geração em lote)
# =================================================================================================================================================================


class ParecerProcessoProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PARECERES"

    id: Mapped[int] = mapped_column(primary_key=True)
    processo_id: Mapped[int] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PROCESSOS.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    processo: Mapped[str] = mapped_column(String(25), index=True)
    modalidade: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    resultado: Mapped[Optional[str]] = mapped_column(String(25), nullable=True)
    id_serie: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)
    numero_parecer: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    ano_parecer: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # JSON serializado com todos os campos preenchidos/analisados no formulário do modal
    dados_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")

    # Controle de prontidão para lote e status de envio ao SEI
    # Status possíveis: 'APTO_LOTE', 'RASCUNHO', 'GERADO_SEI', 'ERRO_SEI'
    apto_lote: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(25), nullable=False, default="APTO_LOTE", index=True)

    documento_sei: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    link_acesso_sei: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ultimo_erro: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    usuario_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    gerado_por_usuario_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    gerado_em: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    atualizado_em: Mapped[datetime] = mapped_column(
        default=datetime.now, onupdate=datetime.now
    )
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    processo_ref: Mapped["ProcessoProgressaoPromocao"] = db.relationship(
        "ProcessoProgressaoPromocao", back_populates="parecer"
    )
