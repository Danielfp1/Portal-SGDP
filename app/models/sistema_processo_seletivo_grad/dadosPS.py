from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, time

from app.config.db import db

class dados_servidores(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_AUTOGED_DADOS_PS2022'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str] = mapped_column(String(100))
    cpf:                        Mapped[str] = mapped_column(String(14))
    processo:                   Mapped[str] = mapped_column(String(20))
    status:                     Mapped[str] = mapped_column(String(80))
    admitido:                   Mapped[bool] = mapped_column()
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
