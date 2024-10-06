from sqlalchemy.orm import Mapped
from datetime import datetime

from app.config.db import db

class UpdateLog(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_UPDATE_LOGS'

    # Define as colunas da tabela
    fonte:              Mapped[str]
    tipo:               Mapped[str]
    identificador:      Mapped[int]
    mensagem:           Mapped[str]
    horario:            Mapped[datetime]