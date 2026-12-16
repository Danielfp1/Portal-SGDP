# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, NVARCHAR, text
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

# =================================================================================================================================================================
# Models de Controle Cíclico de Portarias (Promoção Vertical e Progressão Horizontal)
# =================================================================================================================================================================


class PortariaProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(NVARCHAR(20), nullable=False)
    numero_portaria: Mapped[Optional[str]] = mapped_column(NVARCHAR(50), nullable=True)
    processo_sei: Mapped[str] = mapped_column(NVARCHAR(40), nullable=False)
    id_unidade_sei: Mapped[str] = mapped_column(NVARCHAR(20), nullable=False)
    data_efeitos: Mapped[str] = mapped_column(NVARCHAR(80), nullable=False)
    qtd_servidores: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    documento_sei: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    link_acesso_sei: Mapped[Optional[str]] = mapped_column(NVARCHAR(500), nullable=True)
    status: Mapped[str] = mapped_column(
        NVARCHAR(30), nullable=False, default="GERADO_SEI", server_default=text("'GERADO_SEI'")
    )
    ultimo_erro: Mapped[Optional[str]] = mapped_column(NVARCHAR(None), nullable=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, server_default=text("GETDATE()")
    )

    itens: Mapped[List["PortariaItemProgressaoPromocao"]] = db.relationship(
        "PortariaItemProgressaoPromocao",
        back_populates="portaria",
        cascade="all, delete-orphan",
    )


class PortariaItemProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIA_ITENS"
    __table_args__ = (
        Index("IX_PORTARIA_ITENS_PROC_TIPO", "processo_id", "tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    portaria_id: Mapped[int] = mapped_column(
        ForeignKey(
            "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PORTARIAS.id",
            ondelete="CASCADE",
            name="FK_PORTARIA_ITEM_PORTARIA",
        ),
        nullable=False,
    )
    processo_id: Mapped[int] = mapped_column(Integer, nullable=False)
    tipo: Mapped[str] = mapped_column(NVARCHAR(20), nullable=False)
    cpf_mascarado: Mapped[Optional[str]] = mapped_column(NVARCHAR(25), nullable=True)
    vinculo_numero: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    nome: Mapped[Optional[str]] = mapped_column(NVARCHAR(250), nullable=True)
    processo: Mapped[Optional[str]] = mapped_column(NVARCHAR(40), nullable=True)
    classe_atual: Mapped[Optional[str]] = mapped_column(NVARCHAR(15), nullable=True)
    classe_destino: Mapped[Optional[str]] = mapped_column(NVARCHAR(15), nullable=True)
    nivel_atual: Mapped[Optional[str]] = mapped_column(NVARCHAR(15), nullable=True)
    nivel_destino: Mapped[Optional[str]] = mapped_column(NVARCHAR(15), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, server_default=text("GETDATE()")
    )

    portaria: Mapped["PortariaProgressaoPromocao"] = db.relationship(
        "PortariaProgressaoPromocao",
        back_populates="itens",
    )
