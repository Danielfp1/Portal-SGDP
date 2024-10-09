from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class Contato(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CONTATOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    tipo_contato:               Mapped[str]
    contato:                    Mapped[str]
