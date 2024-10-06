from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class Referencia(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_REFERENCIAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    mes:                        Mapped[int]
    ano:                        Mapped[int]
    comparativos_de_diferencas: Mapped[int]
    comparativos:               Mapped[int]
    bloqueios:                  Mapped[int]
    entrega_tesouro:            Mapped[int]