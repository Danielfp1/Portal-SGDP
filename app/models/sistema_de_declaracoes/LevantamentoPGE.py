from typing import Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean
from app.config.db import db

class LevantamentoPGE(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_DECLARACOES_LEVANTAMENTO_PGE_EQUIPARACAO_DE_PISO'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    cpf:                        Mapped[str] = mapped_column(String(14))
    cod_funcao:                 Mapped[int] = mapped_column()
    funcao:                     Mapped[str] = mapped_column(String(70))
    data_inicio:                Mapped[datetime] = mapped_column()
    data_termino:               Mapped[Optional[datetime]] = mapped_column()
    ch_semanal:                 Mapped[Optional[int]] = mapped_column()
    ch_mensal:                  Mapped[Optional[int]] = mapped_column()
    invalidado:                 Mapped[bool] = mapped_column(server_default=db.false())
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.