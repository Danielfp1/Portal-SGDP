# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS_VINCULOS
# =================================================================================================================================================================

class SolicitacaoAtestadoVinculo(db.Model):
    #  Nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS_VINCULOS"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    solicitacao_atestado_id:        Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS.
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com outras tabelas
# =================================================================================================================================================================

    solicitacao_atestado:           Mapped["SolicitacaoAtestado"] = db.relationship("SolicitacaoAtestado", back_populates='solicitacao_atestado_vinculos')
    vinculo:                        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='vinculo_solicitacoes_atestados')