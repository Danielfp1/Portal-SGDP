from datetime import datetime
from typing import Optional

from sqlalchemy import String, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class HistoricoComissionados(db.Model):
    # Histórico de todas as alterações do Controle de Comissionados
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_HISTORICO"
    __table_args__ = (
        CheckConstraint(
            "acao IN ('INCLUSAO','ALTERACAO','ENCERRAMENTO','INATIVACAO','REATIVACAO','CORRECAO','IMPORTACAO')",
            name="CK_FOLHA_COMISSIONADOS_HIST_ACAO",
        ),
        CheckConstraint("origem IN ('TELA','IMPORTACAO')", name="CK_FOLHA_COMISSIONADOS_HIST_ORIGEM"),
        Index("IX_FOLHA_COMISSIONADOS_HIST_ENTIDADE", "entidade", "registro_id"),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    entidade:               Mapped[str] = mapped_column(String(50))  # UNIDADE | TIPO_CARGO | POSTO | OCUPACAO | REMANEJAMENTO
    registro_id:            Mapped[int] = mapped_column()  # Id do registro alterado na tabela da entidade
    acao:                   Mapped[str] = mapped_column(String(20))  # INCLUSAO | ALTERACAO | ENCERRAMENTO | INATIVACAO | REATIVACAO | CORRECAO | IMPORTACAO
    dados_antes:            Mapped[Optional[dict]] = mapped_column(db.JSON)  # Estado anterior (NVARCHAR(MAX) com JSON)
    dados_depois:           Mapped[Optional[dict]] = mapped_column(db.JSON)  # Estado posterior (NVARCHAR(MAX) com JSON)
    motivo:                 Mapped[Optional[str]] = mapped_column(String(500))  # Justificativa da alteração
    origem:                 Mapped[str] = mapped_column(String(20))  # TELA | IMPORTACAO
    usuario_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que fez a alteração (nulo na importação)
    data_hora:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da alteração

    