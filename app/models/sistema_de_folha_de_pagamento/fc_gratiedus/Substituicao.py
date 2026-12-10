# ESPELHO: manter idêntico no repositório Portal-SGDP
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .Concessao import Concessao


class Substituicao(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SUBSTITUICOES"
    __table_args__ = (
        CheckConstraint("tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO', 'COMISSIONADO')", name="CK_FCGRAT_SUBSTITUICAO_VINCULO"),
        CheckConstraint("situacao IN ('ATIVA', 'CANCELADA')", name="CK_FCGRAT_SUBSTITUICAO_SITUACAO"),
        CheckConstraint("data_fim IS NULL OR data_fim >= data_inicio", name="CK_FCGRAT_SUBSTITUICAO_PERIODO"),
        CheckConstraint("vinculo_id IS NULL OR vinculo_externo IS NULL", name="CK_FCGRAT_SUBSTITUICAO_VINCULO_EXCLUSIVO"),
        CheckConstraint(
            "tipo_afastamento IS NULL OR tipo_afastamento IN ('LICENCA_MEDICA', 'LICENCA_MATERNIDADE', 'FERIAS', 'OUTRO')",
            name="CK_FCGRAT_SUBSTITUICAO_TIPO_AFASTAMENTO",
        ),
        Index("IX_FCGRAT_SUBSTITUICAO_CONCESSAO_PERIODO", "concessao_id", "data_inicio", "data_fim"),
        Index("IX_FCGRAT_SUBSTITUICAO_CPF_PERIODO", "cpf", "data_inicio", "data_fim"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # Identificador da substituição.
    concessao_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES.id", name="FK_FCGRAT_SUBSTITUICAO_CONCESSAO"))  # Concessão do titular (cargo GESTOR).
    cpf: Mapped[str] = mapped_column(String(11))  # CPF do substituto (somente dígitos).
    nome: Mapped[str] = mapped_column(Unicode(200))  # Nome do substituto.
    tipo_vinculo: Mapped[str] = mapped_column(String(15))  # EFETIVO, TEMPORARIO, EXTERNO ou COMISSIONADO (12 caracteres).
    vinculo_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_VINCULOS.id", name="FK_FCGRAT_SUBSTITUICAO_VINCULO"))  # Vínculo interno, quando existir.
    vinculo_externo: Mapped[str | None] = mapped_column(Unicode(100))  # Vínculo externo (exclusivo com vinculo_id).
    identificacao_funcional: Mapped[str | None] = mapped_column(Unicode(100))  # Identificação funcional informada.
    data_inicio: Mapped[date] = mapped_column(Date)  # Início do afastamento do titular.
    data_fim: Mapped[date | None] = mapped_column(Date)  # Fim; nulo = afastamento sem data de retorno.
    motivo: Mapped[str] = mapped_column(Unicode(200))  # Motivo do afastamento.
    tipo_afastamento: Mapped[str | None] = mapped_column(String(30))  # Tipo do afastamento do titular (nulo nos registros antigos).
    ato_numero: Mapped[str | None] = mapped_column(Unicode(60))  # Número do ato, quando houver.
    ato_data: Mapped[date | None] = mapped_column(Date)  # Data do ato, quando houver.
    observacao: Mapped[str | None] = mapped_column(Unicode(500))  # Observação livre.
    situacao: Mapped[str] = mapped_column(String(10), default="ATIVA")  # ATIVA ou CANCELADA.
    justificativa_cancelamento: Mapped[str | None] = mapped_column(Unicode(500))  # Obrigatória ao cancelar.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_SUBSTITUICAO_USUARIO"))  # Usuário responsável.
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data de criação.
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)  # Data de atualização.

    concessao: Mapped["Concessao"] = relationship()
    vinculo = relationship("Vinculo")
