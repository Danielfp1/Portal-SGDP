from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.Rubrica import Rubrica

class RubricaGrupo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS_GRUPOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    descricao:              Mapped[int]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    rubricas:          Mapped[List["Rubrica"]] = db.relationship("Rubrica", back_populates='grupo_rubrica')