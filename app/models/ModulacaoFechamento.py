# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.Referencia import Referencia
    from app.models.Vinculo import Vinculo
    from app.models.Funcao import Funcao
    from app.models.Unidade import Unidade
    from app.models.AulaFechamento import AulaFechamento

# =================================================================================================================================================================
# Model de ModulacaoFechamento
# =================================================================================================================================================================

class ModulacaoFechamento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_MODULACOES_FECHAMENTO'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id'))
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    funcao_id:          Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'))
    unidade_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    data_inicio:        Mapped[date]
    data_fim:           Mapped[date]
    carga_horaria:      Mapped[int]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    referencia:         Mapped["Referencia"] = db.relationship("Referencia", back_populates='modulacoes_fechamento')
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='modulacoes_fechamento')
    funcao:             Mapped["Funcao"] = db.relationship("Funcao", back_populates='modulacoes_fechamento')
    unidade:            Mapped["Unidade"] = db.relationship("Unidade", back_populates='modulacoes_fechamento')
    aulas:              Mapped[List["AulaFechamento"]] = db.relationship("AulaFechamento", back_populates='modulacao')