from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class EscolaEstrutura(db.Model):
    """
    Model racionalizado para caracterização pedagógica e administrativa (Escolas Estrutura.xlsx).
    Define regras de jornada de trabalho (Hora-Aula vs Hora-Relógio).
    """
    __tablename__ = 'SGDP_ESCOLAS_ESTRUTURA'

    # Chave Primária e Estrangeira única ligada à SGDP_UNIDADES
    unidade_id: Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), primary_key=True)

    # Caracterização do Regime de Ensino
    caracterizacao_escola: Mapped[Optional[str]] = mapped_column(String(150))  # Ex: CEPI 7H, CEPI 9H, REGULAR, CPMG
    modalidade_ensino: Mapped[Optional[str]] = mapped_column(String(150))
    porte_escola: Mapped[Optional[str]] = mapped_column(String(50))
    tipo_gestao: Mapped[Optional[str]] = mapped_column(String(100))

    # Auditoria
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # USAR back_populates EM VEZ DE backref
    unidade: Mapped["Unidade"] = relationship("Unidade", back_populates="escola_estrutura", uselist=False)