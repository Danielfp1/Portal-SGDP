from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Servidor(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SERVIDORES'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    cpf:                Mapped[str] = mapped_column(unique=True)
    nome:               Mapped[str]
    data_nascimento:    Mapped[date]
    sexo:               Mapped[str]
    rg:                 Mapped[str]
    escolaridade:       Mapped[str]
    nome_mae:           Mapped[str]
