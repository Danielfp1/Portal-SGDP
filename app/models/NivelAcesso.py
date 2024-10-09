from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.Acesso import Acesso

class NivelAcesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_NIVEIS_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nivel:              Mapped[int]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    acessos:            Mapped[List["Acesso"]] = db.relationship('Acesso', back_populates='nivel_acesso')