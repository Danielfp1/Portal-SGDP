from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

class Atualizacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ATUALIZACOES'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    tabela:                 Mapped[str]
    ultima_atualizacao:     Mapped[datetime]
    atualizado_em:          Mapped[datetime]
    criado_em:              Mapped[datetime]