from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Integer, ForeignKey, Index, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class Turma(db.Model):
    """
    Model para cadastro de turmas físicas do SIGE (Turma.xlsx).
    Mapeia a estrutura real de séries/turmas para resolução de Eletivas e Trilhas.
    """
    __tablename__ = 'SGDP_TURMAS'

    # Chave Primária Auto-Incremental (pois CÓD. TURMA no Excel pode repetir)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Chave de Relacionamento com a Unidade Escolar
    unidade_id: Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), index=True)

    # Identificador do SIGE
    codigo_turma: Mapped[Optional[int]] = mapped_column(Integer, index=True) # CÓD. TURMA
    
    dep_administrativa: Mapped[Optional[str]] = mapped_column(String(100))
    convenio: Mapped[Optional[str]] = mapped_column(String(100))
    localizacao: Mapped[Optional[str]] = mapped_column(String(100))
    programa_fomento: Mapped[Optional[str]] = mapped_column(String(100))
    processo_municipalizacao: Mapped[Optional[str]] = mapped_column(String(100))

    # Modalidade, Série e Estrutura Específica da Turma
    turno: Mapped[Optional[str]] = mapped_column(String(50))
    tipo_mediacao: Mapped[Optional[str]] = mapped_column(String(100))
    ensino_modalidade: Mapped[Optional[str]] = mapped_column(String(100))
    ensino_nivel: Mapped[Optional[str]] = mapped_column(String(100))
    cod_composicao: Mapped[Optional[int]] = mapped_column(Integer)
    composicao: Mapped[Optional[str]] = mapped_column(String(200))
    cod_serie: Mapped[Optional[int]] = mapped_column(Integer)
    serie: Mapped[Optional[str]] = mapped_column(String(50))
    turma: Mapped[Optional[str]] = mapped_column(String(100))

    # Indicadores Organizacionais
    local_diferenciado: Mapped[Optional[str]] = mapped_column(String(100))
    integral: Mapped[Optional[str]] = mapped_column(String(3))
    multisseriada: Mapped[Optional[str]] = mapped_column(String(3))
    parceiro: Mapped[Optional[str]] = mapped_column(String(100))
    turma_em_extensao: Mapped[Optional[str]] = mapped_column(String(3))
    extensao_rural_urbana: Mapped[Optional[str]] = mapped_column(String(50))
    nome_extensao: Mapped[Optional[str]] = mapped_column(String(150))
    distancia_sede_km: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Quantitativo de Alunos
    capacidade: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_alunos_frequentes: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_alunos_transferidos: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_infrequencia_escolar: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_alunos_falecidos: Mapped[Optional[int]] = mapped_column(Integer)

    # Auditoria
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    unidade: Mapped[Optional["Unidade"]] = relationship("Unidade", back_populates="turmas_sige")

    __table_args__ = (
        Index('idx_turmas_escola_serie', 'unidade_id', 'cod_serie'),
    )