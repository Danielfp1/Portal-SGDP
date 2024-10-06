from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class RubricaGrupo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS_GRUPOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nivel:              Mapped[int]