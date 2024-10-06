from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class NivelAcesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_NIVEIS_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nivel:              Mapped[int]