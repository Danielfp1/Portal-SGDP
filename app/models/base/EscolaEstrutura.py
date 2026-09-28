from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, ForeignKey, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

class EscolaEstrutura(db.Model):
    """
    Model para caracterização pedagógica e administrativa (Escolas Estrutura.xlsx).
    """
    __tablename__ = 'SGDP_ESCOLAS_ESTRUTURA'

    unidade_id: Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), primary_key=True)

    dependencia_administrativa: Mapped[Optional[str]] = mapped_column(String(150))
    convenio: Mapped[Optional[str]] = mapped_column(String(150))
    tipo_de_atendimento: Mapped[Optional[str]] = mapped_column(String(150))
    localizacao: Mapped[Optional[str]] = mapped_column(String(150))
    natureza_de_ocupacao: Mapped[Optional[str]] = mapped_column(String(150))
    salas_ativas: Mapped[Optional[int]] = mapped_column(Integer)
    lab_informatica: Mapped[Optional[str]] = mapped_column(String(3))
    lab_ciencias: Mapped[Optional[str]] = mapped_column(String(3))
    biblioteca: Mapped[Optional[str]] = mapped_column(String(3))
    sala_professores: Mapped[Optional[str]] = mapped_column(String(3))
    quadra: Mapped[Optional[str]] = mapped_column(String(3))
    banheiro: Mapped[Optional[str]] = mapped_column(String(3))
    local_funcionamento: Mapped[Optional[str]] = mapped_column(String(150))
    registro_conselho: Mapped[Optional[str]] = mapped_column(String(3))
    coordenador: Mapped[Optional[str]] = mapped_column(String(150))
    gestor: Mapped[Optional[str]] = mapped_column(String(150))
    logradouro: Mapped[Optional[str]] = mapped_column(String(500))
    programa_fomento: Mapped[Optional[str]] = mapped_column(String(3))
    composicao: Mapped[Optional[str]] = mapped_column(String(1000))

    # caracterizacao_escola: Mapped[Optional[str]] = mapped_column(String(150))
    # modalidade_ensino: Mapped[Optional[str]] = mapped_column(String(150))
    # porte_escola: Mapped[Optional[str]] = mapped_column(String(50))
    # tipo_gestao: Mapped[Optional[str]] = mapped_column(String(100))

    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    unidade: Mapped["Unidade"] = relationship("Unidade", back_populates="escola_estrutura", uselist=False)