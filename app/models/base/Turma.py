from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Integer, ForeignKey, Index, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class Turma(db.Model):
    """
    Model racionalizado para cadastro de turmas físicas do SIGE (Turma.xlsx).
    Mapeia a estrutura real de séries/turmas para resolução de Eletivas e Trilhas.
    """
    __tablename__ = 'SGDP_TURMAS'

    # Chave Primária: CÓD. TURMA do SIGE
    codigo_turma: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Chaves de Relacionamento com a Unidade
    unidade_id: Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), index=True)

    # Modalidade, Série e Estrutura Específica da Turma
    ensino_modalidade: Mapped[Optional[str]] = mapped_column(String(100))
    ensino_nivel: Mapped[Optional[str]] = mapped_column(String(100))
    composicao: Mapped[Optional[str]] = mapped_column(String(200))
    cod_serie: Mapped[Optional[int]] = mapped_column(Integer)
    serie: Mapped[Optional[str]] = mapped_column(String(50))
    turma: Mapped[Optional[str]] = mapped_column(String(100))
    turno: Mapped[Optional[str]] = mapped_column(String(50))

    # Indicadores Organizacionais da Turma
    semestral: Mapped[Optional[str]] = mapped_column(String(3))
    integral: Mapped[Optional[str]] = mapped_column(String(1))
    multisseriada: Mapped[Optional[str]] = mapped_column(String(1))
    prisional: Mapped[Optional[str]] = mapped_column(String(1))
    internacao: Mapped[Optional[str]] = mapped_column(String(2))
    
    # Quantitativo de Alunos Matriculados
    qtd_alunos: Mapped[Optional[int]] = mapped_column(Integer)

    # Auditoria
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    unidade: Mapped[Optional["Unidade"]] = relationship("Unidade", back_populates="turmas_sige")

    __table_args__ = (
        Index('idx_turmas_escola_serie', 'unidade_id', 'cod_serie'),
    )