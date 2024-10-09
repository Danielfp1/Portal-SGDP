from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Servidor import Servidor

class Contato(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CONTATOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    tipo_contato:               Mapped[str]
    contato:                    Mapped[str]
    atualizado_em:              Mapped[datetime]
    criado_em:                  Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    servidor:                   Mapped["Servidor"] = db.relationship("Servidor", back_populates='contatos')