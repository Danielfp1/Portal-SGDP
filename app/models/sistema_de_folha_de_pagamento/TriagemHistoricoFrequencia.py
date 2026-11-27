# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
from datetime import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, Unicode, Numeric, CheckConstraint, Index
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_folha_de_pagamento.AlertaFrequencia import AlertaFrequencia


class TriagemHistoricoFrequencia(db.Model):
    # Histórico (só INSERT) de cada mudança de status de triagem de um alerta. Os campos *_no_momento congelam o alerta
    # como estava na triagem, para medir falsos positivos por tipo de alerta e faixa de semelhança.
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_TRIAGEM_HISTORICO"
    __table_args__ = (
        CheckConstraint("status_anterior IN ('pendente','em_analise','descartado','encaminhado')", name="CK_FOLHA_FREQUENCIA_TRIAGEM_ANTERIOR"),
        CheckConstraint("status_novo IN ('pendente','em_analise','descartado','encaminhado')", name="CK_FOLHA_FREQUENCIA_TRIAGEM_NOVO"),
        CheckConstraint("nivel_no_momento IN ('ALTO','MEDIO')", name="CK_FOLHA_FREQUENCIA_TRIAGEM_NIVEL"),
        Index("IX_FOLHA_FREQUENCIA_TRIAGEM_ALERTA", "alerta_id", "criado_em"),
    )

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    alerta_id:                  Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_ALERTAS.id"))  # Alerta triado
    usuario_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que fez a triagem
    status_anterior:            Mapped[str] = mapped_column(String(20))  # Status antes da mudança
    status_novo:                Mapped[str] = mapped_column(String(20))  # Status depois da mudança
    justificativa:              Mapped[Optional[str]] = mapped_column(Unicode(2000))  # Justificativa da decisão
    nivel_no_momento:           Mapped[str] = mapped_column(String(5))  # Nível do alerta no momento da triagem
    tipo_alerta_no_momento:     Mapped[str] = mapped_column(String(40))  # Tipo do alerta no momento da triagem
    semelhanca_no_momento:      Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))  # Semelhança no momento da triagem
    criado_em:                  Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data e hora da triagem

    # Relacionamentos
    alerta:                     Mapped["AlertaFrequencia"] = relationship(back_populates="triagens")
    usuario:                    Mapped["Servidor"] = relationship()  # Servidor que fez a triagem
