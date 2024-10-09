from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Sistema import Sistema

class Sistema(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nome:               Mapped[str]
    versao:             Mapped[str]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    acessos = db.relationship('Acesso', back_populates='sistema')