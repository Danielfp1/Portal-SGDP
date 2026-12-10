from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, String, Unicode
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from .ConcessaoAto import ConcessaoAto
    from .ConcessaoHistorico import ConcessaoHistorico
    from .Escola import Escola
    from .Lotacao import Lotacao
    from .Simbolo import Simbolo


class Concessao(db.Model):
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_CONCESSOES"
    __table_args__ = (
        CheckConstraint("tipo_vinculo IN ('EFETIVO', 'TEMPORARIO', 'EXTERNO', 'COMISSIONADO')", name="CK_FCGRAT_CONCESSAO_VINCULO"),
        CheckConstraint("recebimento IN ('INTEGRAL', 'SOMENTE_FIXA', 'NAO_RECEBE')", name="CK_FCGRAT_CONCESSAO_RECEBIMENTO"),
        CheckConstraint("data_fim IS NULL OR data_fim >= data_inicio", name="CK_FCGRAT_CONCESSAO_PERIODO"),
        CheckConstraint("vinculo_id IS NULL OR vinculo_externo IS NULL", name="CK_FCGRAT_CONCESSAO_VINCULO_EXCLUSIVO"),
        Index("IX_FCGRAT_CONCESSAO_CPF_PERIODO", "cpf", "data_inicio", "data_fim"),
        Index("IX_FCGRAT_CONCESSAO_ESCOLA_CARGO", "escola_id", "cargo", "data_inicio", "data_fim"),
        Index("IX_FCGRAT_CONCESSAO_SIMBOLO_PERIODO", "simbolo_id", "data_inicio", "data_fim"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # Identificador da concessão.
    cpf: Mapped[str] = mapped_column(String(11))  # CPF do servidor (somente dígitos).
    nome: Mapped[str] = mapped_column(Unicode(200))  # Nome do servidor.
    vinculo_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_VINCULOS.id", name="FK_FCGRAT_CONCESSAO_VINCULO"))  # Vínculo interno, quando existir.
    vinculo_externo: Mapped[str | None] = mapped_column(Unicode(100))  # Vínculo externo (exclusivo com vinculo_id).
    identificacao_funcional: Mapped[str | None] = mapped_column(Unicode(100))  # Identificação funcional.
    tipo_vinculo: Mapped[str] = mapped_column(String(15))  # EFETIVO, TEMPORARIO, EXTERNO ou COMISSIONADO (12 caracteres).
    simbolo_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_SIMBOLOS.id", name="FK_FCGRAT_CONCESSAO_SIMBOLO"))  # Símbolo concedido.
    escola_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_ESCOLAS.id", name="FK_FCGRAT_CONCESSAO_ESCOLA"))  # Escola da concessão.
    cargo: Mapped[str | None] = mapped_column(String(40))  # Cargo exercido.
    lotacao_id: Mapped[int | None] = mapped_column(ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FCGRAT_LOTACOES.id", name="FK_FCGRAT_CONCESSAO_LOTACAO"))  # Lotação.
    forma_ingresso: Mapped[str | None] = mapped_column(String(12))  # Forma de ingresso.
    recebimento: Mapped[str] = mapped_column(String(15))  # INTEGRAL, SOMENTE_FIXA ou NAO_RECEBE.
    motivo_recebimento: Mapped[str | None] = mapped_column(Unicode(500))  # Motivo do tipo de recebimento.
    data_inicio: Mapped[date] = mapped_column(Date)  # Início da concessão.
    data_fim: Mapped[date | None] = mapped_column(Date)  # Fim da concessão.
    motivo_encerramento: Mapped[str | None] = mapped_column(Unicode(500))  # Motivo do encerramento.
    so_controle: Mapped[bool] = mapped_column(Boolean, default=False)  # Registro apenas de controle.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SERVIDORES.id", name="FK_FCGRAT_CONCESSAO_USUARIO"))  # Usuário responsável.
    criado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data de criação.
    atualizado_em: Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now)  # Data de atualização.

    simbolo: Mapped["Simbolo"] = relationship()
    escola: Mapped["Escola | None"] = relationship()
    lotacao: Mapped["Lotacao | None"] = relationship()
    vinculo = relationship("Vinculo")
    atos: Mapped[list["ConcessaoAto"]] = relationship(back_populates="concessao")
    historico: Mapped[list["ConcessaoHistorico"]] = relationship(back_populates="concessao")
