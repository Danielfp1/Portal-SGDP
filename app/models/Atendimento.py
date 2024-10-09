from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.Servidor import Servidor
    from app.models.CoordenacaoRegional import CoordenacaoRegional

class Atendimento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ATENDIMENTOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
    data_atendimento:           Mapped[datetime]
    descricao:                  Mapped[str]
    status:                     Mapped[str]
    atualizado_em:              Mapped[datetime]
    criado_em:                  Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    servidor:                   Mapped["Servidor"] = db.relationship("Servidor", back_populates='atendimentos')
    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='atendimentos')