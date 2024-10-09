from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Usuario import Usuario
    from app.models.Sistema import Sistema
    from app.models.NivelAcesso import NivelAcesso

class Acesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    usuario_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_USUARIOS.id'))
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMAS.id'))
    nivel_acesso_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_NIVEIS_ACESSOS.id'))
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    usuario:            Mapped["Usuario"] = db.relationship('Usuario', back_populates='acessos')
    sistema:            Mapped["Sistema"] = db.relationship('Sistema', back_populates='acessos')
    nivel_acesso:       Mapped["NivelAcesso"] = db.relationship('NivelAcesso', back_populates='acessos')