from typing import List
from flask_login import UserMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

class Usuario(db.Model, UserMixin):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_USUARIOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    servidor_id:        Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    hash_senha:         Mapped[str]

    # Define as referências em outras tabelas
    servidor:           Mapped["Servidor"] = relationship("Servidor") # type: ignore
    acessos:            Mapped[List["Acesso"]] = relationship("Acesso") # type: ignore