from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class EscolaQuantitativo(db.Model):
    """
    Model para métricas físicas e quantitativas da Unidade Escolar (Escolas Quantitativos.xlsx).
    """
    __tablename__ = 'SGDP_ESCOLAS_QUANTITATIVOS'

    # Chave Primária e Estrangeira única ligada diretamente à SGDP_UNIDADES
    unidade_id: Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), primary_key=True)

    # Classificação Operacional e Estrutural
    dep_administrativa: Mapped[Optional[str]] = mapped_column(String(50))
    convenio: Mapped[Optional[str]] = mapped_column(String(100))
    porte: Mapped[Optional[str]] = mapped_column(String(100))
    capacidade: Mapped[Optional[str]] = mapped_column(String(100))
    qtd_alunos: Mapped[Optional[int]] = mapped_column(Integer)
    composicoes: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Quantitativo de Pessoal
    qtd_prof_efetivo: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_prof_temporario: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_adm_efetivo: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_adm_temporario: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Quantitativo de Turmas e Infraestrutura Frequente
    qtd_turmas_ef: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_turmas_em: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_turmas_eja: Mapped[Optional[int]] = mapped_column(Integer)
    qtd_salas_ativas: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Dados Geográficos e Operacionais
    ocupacao: Mapped[Optional[str]] = mapped_column(String(100))
    latitude: Mapped[Optional[str]] = mapped_column(String(100))
    longitude: Mapped[Optional[str]] = mapped_column(String(100))
    localizacao: Mapped[Optional[str]] = mapped_column(String(50))

    # Auditoria
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    unidade: Mapped["Unidade"] = relationship("Unidade", back_populates="escola_quantitativo", uselist=False)