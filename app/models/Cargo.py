from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.CargoGrupo import CargoGrupo
    from app.models.VinculoCargo import VinculoCargo

class Cargo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    descricao:              Mapped[str]
    cargos_grupos_id:       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS_GRUPOS.id'))
    estrutura_salarial:     Mapped[str]
    jornada_de_trabalho:    Mapped[str]
    simbolo:                Mapped[str]
    data_de_extincao:       Mapped[date]
    atualizado_em:          Mapped[datetime]
    criado_em:              Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    cargo_grupo:          Mapped["CargoGrupo"] = db.relationship("CargoGrupo", back_populates='cargos')
    vinculos_cargos:      Mapped[List["VinculoCargo"]] = db.relationship("VinculoCargo", back_populates='cargo')