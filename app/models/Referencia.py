from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.RubricaVinculoFechamento import RubricaVinculoFechamento
    from app.models.ModulacaoFechamento import ModulacaoFechamento

class Referencia(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_REFERENCIAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    mes:                        Mapped[int]
    ano:                        Mapped[int]
    comparativos_de_diferencas: Mapped[int]
    comparativos:               Mapped[int]
    bloqueios:                  Mapped[int]
    entrega_tesouro:            Mapped[int]
    atualizado_em:              Mapped[datetime]
    criado_em:                  Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    modulacoes_fechamento:        Mapped[List["ModulacaoFechamento"]] = db.relationship("ModulacaoFechamento", back_populates='referencia')
    rubricas_vinculos_fechamento: Mapped[List["RubricaVinculoFechamento"]] = db.relationship("RubricaVinculoFechamento", back_populates='referencia')