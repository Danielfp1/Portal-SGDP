from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.AtendimentoCoordenacaoRegional import AtendimentoCoordenacaoRegional
    from app.models.Unidade import Unidade
    from app.models.UnidadeHistorico import UnidadeHistorico
    from app.models.Atendimento import Atendimento
    from app.models.Municipio import Municipio

class CoordenacaoRegional(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_COORDENACOES_REGIONAIS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str]
    atualizado_em:              Mapped[datetime]
    criado_em:                  Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    horarios_atendimento:       Mapped["AtendimentoCoordenacaoRegional"] = db.relationship("AtendimentoCoordenacaoRegional", back_populates='coordenacao_regional')
    unidades:                   Mapped[List["Unidade"]] = db.relationship("Unidade", back_populates='coordenacao_regional')
    unidades_historico:         Mapped[List["UnidadeHistorico"]] = db.relationship("UnidadeHistorico", back_populates='coordenacao_regional')
    atendimentos:               Mapped[List["Atendimento"]] = db.relationship("Atendimento", back_populates='coordenacao_regional')
    municipios:                 Mapped[List["Municipio"]] = db.relationship("Municipio", back_populates='coordenacao_regional')