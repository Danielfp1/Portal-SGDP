from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.Modulacao import Modulacao
    from app.models.ModulacaoFechamento import ModulacaoFechamento

class Funcao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_FUNCOES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    descricao:                  Mapped[str]
    classificacao:              Mapped[str]
    data_inicio_da_vigencia:    Mapped[date]
    data_fim_da_vigencia:       Mapped[date]
    atualizado_em:              Mapped[datetime]
    criado_em:                  Mapped[datetime]

    # Define os relacionamentos com as outras tabelas
    modulacoes:                 Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='funcao')
    modulacoes_fechamento:      Mapped[List["ModulacaoFechamento"]] = db.relationship("ModulacaoFechamento", back_populates='funcao')