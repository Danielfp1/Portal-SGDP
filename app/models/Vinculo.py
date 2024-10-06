from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Vinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    vinculo:            Mapped[str]
    servidor_id:        Mapped[int]
    situacao_vinculo:   Mapped[str]
    data_inicio:        Mapped[date]
    data_fim:           Mapped[date]