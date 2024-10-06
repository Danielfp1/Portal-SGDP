from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Funcao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_FUNCOES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    descricao:                  Mapped[str]
    classificacao:              Mapped[str]
    data_inicio_da_vigencia:    Mapped[date]
    data_fim_da_vigencia:       Mapped[date]
