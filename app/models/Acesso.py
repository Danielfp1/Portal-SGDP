from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class Acesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    usuario_id:         Mapped[int] = mapped_column(foreign_key='SGDP_USUARIOS.id')
    sistema_id:         Mapped[int] = mapped_column(foreign_key='SGDP_SISTEMAS.id')
    nivel_acesso:       Mapped[int] = mapped_column(foreign_key='SGDP_NIVEIS_ACESSOS.id')