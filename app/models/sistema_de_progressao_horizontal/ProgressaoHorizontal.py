from typing import Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean
from app.config.db import db

class ProgressaoHorizontal(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROGRESSAO_HORIZONTAL'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str] = mapped_column(String(255))
    cpf:                        Mapped[str] = mapped_column(String(14))
    vinculo:                    Mapped[Optional[str]] = mapped_column(String(20))
    tipo_prof:                  Mapped[int] = mapped_column()
    referencia:                 Mapped[str] = mapped_column(String(1))
    data_inicio:                Mapped[datetime] = mapped_column()
    data_ultima_progressao:     Mapped[Optional[datetime]] = mapped_column()
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
    impedido:                   Mapped[bool] = mapped_column(server_default=db.false())
    razao_impedido:             Mapped[Optional[str]] = mapped_column(String(40))