# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, Unicode, CheckConstraint, Index, text
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.EsquemaVersaoFrequencia import EsquemaVersaoFrequencia


class ExecucaoFrequencia(db.Model):
    # Execução do motor AnaliseFacesPonto (gravada pelo publicador externo; o Portal só lê)
    # Os server_default (GETDATE/0) existem porque o publicador faz INSERT direto no banco, sem passar pelo SQLAlchemy.
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_EXECUCOES"
    __table_args__ = (
        CheckConstraint("status IN ('em_andamento','concluida','falhou')", name="CK_FOLHA_FREQUENCIA_EXECUCOES_STATUS"),
        Index("IX_FOLHA_FREQUENCIA_EXECUCOES_INICIADO", "iniciado_em"),
    )

    STATUS = ("em_andamento", "concluida", "falhou")

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    iniciado_em:                Mapped[datetime] = mapped_column(DATETIME2)  # Início da execução
    finalizado_em:              Mapped[Optional[datetime]] = mapped_column(DATETIME2)  # Fim da execução (nulo enquanto em_andamento)
    status:                     Mapped[str] = mapped_column(String(20))  # em_andamento | concluida | falhou
    versao_motor:               Mapped[Optional[str]] = mapped_column(Unicode(30))  # Versão do AnaliseFacesPonto que gerou a execução
    versao_esquema:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_ESQUEMA_VERSAO.versao"))  # Versão do esquema usada na gravação
    sensibilidade:              Mapped[Optional[str]] = mapped_column(Unicode(30))  # Parâmetro de sensibilidade do motor (texto: aceita número ou rótulo)
    periodo_inicio:             Mapped[Optional[datetime]] = mapped_column(DATETIME2)  # Início do período de batidas analisado
    periodo_fim:                Mapped[Optional[datetime]] = mapped_column(DATETIME2)  # Fim do período de batidas analisado
    maquina_origem:             Mapped[Optional[str]] = mapped_column(Unicode(100))  # Máquina onde o motor rodou
    qtd_servidores_analisados:  Mapped[int] = mapped_column(default=0, server_default=text("0"))  # Quantidade de servidores analisados
    qtd_alertas_alto:           Mapped[int] = mapped_column(default=0, server_default=text("0"))  # Quantidade de alertas de nível ALTO
    qtd_alertas_medio:          Mapped[int] = mapped_column(default=0, server_default=text("0"))  # Quantidade de alertas de nível MEDIO
    criado_em:                  Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, server_default=text("GETDATE()"))  # Data e hora da criação do registro
    atualizado_em:              Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now, server_default=text("GETDATE()"))  # Data e hora da última atualização

    # Relacionamentos
    esquema:                    Mapped["EsquemaVersaoFrequencia"] = relationship(back_populates="execucoes")
