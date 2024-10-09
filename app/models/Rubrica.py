from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.RubricaGrupo import RubricaGrupo
    from app.models.RubricaVinculoFechamento import RubricaVinculoFechamento

class Rubrica(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    grupo_rubricas_id:  Mapped[int] = mapped_column(db.ForeignKey('SGDP_RUBRICAS_GRUPOS.id'))
    nome_abreviado:     Mapped[str]
    classe:             Mapped[str]
    tipo:               Mapped[str]
    data_inclusao:      Mapped[date]
    status:             Mapped[str]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    grupo_rubrica:                Mapped["RubricaGrupo"] = db.relationship("RubricaGrupo", back_populates='rubricas')
    rubricas_vinculos_fechamento: Mapped[List["RubricaVinculoFechamento"]] = db.relationship("RubricaVinculoFechamento", back_populates='rubrica')