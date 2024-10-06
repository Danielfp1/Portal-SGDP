from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class VinculoCargo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS_CARGOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:         Mapped[int] = mapped_column(foreign_key='SGDP_VINCULOS.id')
    cargo_id:           Mapped[int] = mapped_column(foreign_key='SGDP_CARGOS.id')
    data_inicio:        Mapped[date]
    data_fim:           Mapped[date]