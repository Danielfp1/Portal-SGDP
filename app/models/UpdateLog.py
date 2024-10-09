from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

class UpdateLog(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_UPDATE_LOGS'

    # Define as colunas da tabela
    fonte:                  Mapped[str]
    tipo:                   Mapped[str]
    identificador:          Mapped[int]
    valor_identificador:    Mapped[str]
    mensagem:               Mapped[str]
    criado_em:              Mapped[datetime]

    # Define a chave primária composta para tabela de logs
    __table_args__ = (db.PrimaryKeyConstraint('fonte', 'tipo', 'valor_identificador'),)