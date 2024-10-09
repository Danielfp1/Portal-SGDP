from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.Cargo import Cargo

class CargoGrupo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS_GRUPOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    descricao:                      Mapped[str]
    tipo:                           Mapped[str]
    categoria_trabalhador:          Mapped[str]
    unidade_de_pagamento:           Mapped[str]
    tipo_de_contrato_de_trabalho:   Mapped[str]
    regime_previdencia:             Mapped[str]
    status:                         Mapped[str]
    atualizado_em:                  Mapped[datetime]
    criado_em:                      Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    cargos:                         Mapped[List["Cargo"]] = db.relationship("Cargo", back_populates='cargo_grupo')