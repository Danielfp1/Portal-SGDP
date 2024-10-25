# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.ModulacaoFechamento import ModulacaoFechamento

# =================================================================================================================================================================
# Model de AulaFechamento
# =================================================================================================================================================================

class AulaFechamento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_AULAS_FECHAMENTO'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    modulacao_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_MODULACOES_FECHAMENTO.id'))
    codigo_composicao:              Mapped[int]
    composicao:                     Mapped[str]
    serie:                          Mapped[str]
    codigo_turma:                   Mapped[int]
    turma:                          Mapped[str]
    turno:                          Mapped[str]
    integral:                       Mapped[str]
    codigo_disciplina:              Mapped[int]
    disciplina:                     Mapped[str]
    base_matriz:                    Mapped[str]
    codigo_area_de_conhecimento:    Mapped[int]
    area_de_conhecimento:           Mapped[str]
    tipo_carga_horaria:             Mapped[str]
    carga_horaria:                  Mapped[int]
    substituicao:                   Mapped[str]
    data_inicial:                   Mapped[date]
    data_final:                     Mapped[date]
    atualizado_em:                  Mapped[datetime]
    criado_em:                      Mapped[datetime]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    modulacao:                      Mapped["ModulacaoFechamento"] = db.relationship("ModulacaoFechamento", back_populates='aulas')