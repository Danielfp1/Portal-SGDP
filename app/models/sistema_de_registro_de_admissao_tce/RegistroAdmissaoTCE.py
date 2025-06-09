from typing import Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, time

from app.config.db import db

class RegistroAdmissaoTCE(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_REGISTRO_DE_ADMISSAO_TCE'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str] = mapped_column(String(255))
    cpf:                        Mapped[str] = mapped_column(String(14))
    regiao:                     Mapped[str] = mapped_column(String(100))
    materia:                    Mapped[str] = mapped_column(String(100))
    turma:                      Mapped[str] = mapped_column(String(10))
    lista:                      Mapped[int] = mapped_column()
    admitido:                   Mapped[Optional[bool]] = mapped_column(default=False)
    vinculo:                    Mapped[Optional[str]] = mapped_column(String(20))
    data_inicio:                Mapped[Optional[datetime]] = mapped_column()
    data_posse:                 Mapped[Optional[datetime]] = mapped_column()
    processo_sei:               Mapped[Optional[str]] = mapped_column(String(15))
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
