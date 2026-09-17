from datetime import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, Numeric, CheckConstraint, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.PostoComissionados import PostoComissionados
    from app.models.sistema_de_folha_de_pagamento.OcupacaoComissionados import OcupacaoComissionados


class TipoCargoComissionados(db.Model):
    # Catálogo de tipos de cargo comissionado (denominação + símbolo + valores)
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_TIPOS_CARGO"
    __table_args__ = (
        UniqueConstraint("denominacao", name="UQ_FOLHA_COMISSIONADOS_TIPO_DENOM"),
        CheckConstraint("categoria IN ('ESTRUTURA','ASSESSORAMENTO')", name="CK_FOLHA_COMISSIONADOS_TIPO_CATEGORIA"),
        Index("IX_FOLHA_COMISSIONADOS_TIPO_SIMBOLO", "simbolo_normalizado", "categoria"),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    denominacao:            Mapped[str] = mapped_column(String(255))  # Texto exato do catálogo (ex.: "Gerente - DAI-1")
    simbolo:                Mapped[Optional[str]] = mapped_column(String(30))  # Símbolo como informado (ex.: "DAID - 1B")
    simbolo_normalizado:    Mapped[Optional[str]] = mapped_column(String(30))  # Maiúsculo, sem espaço/hífen (ex.: "DAID1B")
    categoria:              Mapped[str] = mapped_column(String(20))  # ESTRUTURA | ASSESSORAMENTO
    jornada:                Mapped[Optional[str]] = mapped_column(String(50))  # Jornada de trabalho (ex.: "40")
    valor_100:              Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))  # Subsídio sem vínculo efetivo
    valor_60:               Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))  # Subsídio com vínculo efetivo
    extinto:                Mapped[bool] = mapped_column(default=False, server_default="0")  # Cargo que não existe mais na estrutura
    ativo:                  Mapped[bool] = mapped_column(default=True, server_default="1")  # Exclusão lógica
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que criou (nulo na importação)
    atualizado_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que atualizou por último

    # Relacionamentos
    postos:                 Mapped[List["PostoComissionados"]] = relationship(back_populates="tipo_cargo")
    ocupacoes:              Mapped[List["OcupacaoComissionados"]] = relationship(back_populates="tipo_cargo")
