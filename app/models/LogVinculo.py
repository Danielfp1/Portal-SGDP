from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Vinculo import Vinculo

class LogVinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_BANCO_DE_DADOS_LOG_VINCULOS'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:             Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    mensagem:               Mapped[str]
    atualizado_em:          Mapped[datetime]
    criado_em:              Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    vinculo:                Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='update_logs')