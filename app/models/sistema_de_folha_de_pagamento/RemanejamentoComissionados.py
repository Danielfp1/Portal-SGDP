from datetime import date, datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, Date, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.UnidadeComissionados import UnidadeComissionados
    from app.models.sistema_de_folha_de_pagamento.OcupacaoComissionados import OcupacaoComissionados


class RemanejamentoComissionados(db.Model):
    # Remanejamento temporário de assessor para outra unidade (intervenção rápida)
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_REMANEJAMENTOS"
    __table_args__ = (
        # No máximo 1 remanejamento aberto (data_fim nula) por ocupação
        Index(
            "UQ_FOLHA_COMISSIONADOS_REMAN_ABERTO",
            "ocupacao_id",
            unique=True,
            mssql_where=text("data_fim IS NULL"),
        ),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    ocupacao_id:            Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_OCUPACOES.id"))  # Ocupação (assessoramento) remanejada
    unidade_destino_id:     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_UNIDADES.id"))  # Unidade onde o assessor vai atuar
    data_inicio:            Mapped[date] = mapped_column(Date)  # Início do remanejamento
    data_prevista_fim:      Mapped[Optional[date]] = mapped_column(Date)  # Término previsto
    data_fim:               Mapped[Optional[date]] = mapped_column(Date)  # Data de retorno (nula = aberto)
    motivo:                 Mapped[Optional[str]] = mapped_column(String(500))  # Motivo/pendência a resolver
    documento:              Mapped[Optional[str]] = mapped_column(String(100))  # Documento/ato (opcional)
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que criou
    atualizado_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que atualizou por último

    # Relacionamentos
    ocupacao:               Mapped["OcupacaoComissionados"] = relationship(back_populates="remanejamentos")
    unidade_destino:        Mapped["UnidadeComissionados"] = relationship()

    @property
    def vencido(self) -> bool:
        """Está aberto (sem data_fim) e a data prevista de término já passou."""

        return self.data_fim is None and self.data_prevista_fim is not None and self.data_prevista_fim < date.today()
