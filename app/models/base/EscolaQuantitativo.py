from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class EscolaQuantitativo(db.Model):
    """
    Model racionalizado para métricas físicas da Unidade Escolar (Escolas Quantitativos.xlsx).
    Mapeia os dados quantitativos usando unidade_id como chave primária e estrangeira.
    """
    __tablename__ = 'SGDP_ESCOLAS_QUANTITATIVOS'

    # Chave Primária e Estrangeira única ligada diretamente ao ID da SGDP_UNIDADES
    unidade_id: Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), primary_key=True)

    # Classificação Operacional Específica
    localizacao: Mapped[Optional[str]] = mapped_column(String(50))
    dep_administrativa: Mapped[Optional[str]] = mapped_column(String(50))
    convenio: Mapped[Optional[str]] = mapped_column(String(100))
    caracteristica: Mapped[Optional[str]] = mapped_column(String(100))

    # Quantitativos Físicos e Estruturais
    qtd_turmas: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_matriculas: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_salas_existentes: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_salas_utilizadas: Mapped[Optional[int]] = mapped_column(Integer)

    # Auditoria
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # USAR back_populates EM VEZ DE backref
    unidade: Mapped["Unidade"] = relationship("Unidade", back_populates="escola_quantitativo", uselist=False)