from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Rubrica(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    grupo_rubricas_id:  Mapped[int] = mapped_column(db.ForeignKey('SGDP_RUBRICAS_GRUPOS.id'))
    nome_abreviado:     Mapped[str]
    classe:             Mapped[str]
    tipo:               Mapped[str]
    data_inclusao:      Mapped[date]
    status:             Mapped[str]