from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Vinculo import Vinculo
    from app.models.Cargo import Cargo

class VinculoCargo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS_CARGOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    cargo_id:           Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    data_inicio:        Mapped[date]
    data_fim:           Mapped[date]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='vinculos_cargos')
    cargo:              Mapped["Cargo"] = db.relationship("Cargo", back_populates='vinculos_cargos')