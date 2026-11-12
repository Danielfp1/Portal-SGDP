# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional, Any, Dict

# Imports de terceiros
from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
    
# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
    from app.models.sistema_de_atestados.Devolucao import Devolucao

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_DEVOLUCOES_ATESTADOS
# =================================================================================================================================================================

class DevolucaoAtestado(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_DEVOLUCOES_ATESTADOS"

    # Colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    devolucao_id:               Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ATESTADOS_DEVOLUCOES.id"))
    atestado_id:                Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ATESTADOS_SOLICITACOES.id"))
    horas_contabilizadas:       Mapped[int] = mapped_column()
    minutos_contabilizados:     Mapped[int] = mapped_column()
    atestado_completo:          Mapped[bool] = mapped_column(server_default=db.false()) # Define se todas as horas e minutos do atestado foram usadas para completar uma jornada completa ou se sobraram horas/minutos que serão usados em calculos futuros.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    
# =================================================================================================================================================================
# Relacionamentos com outras tabelas
# =================================================================================================================================================================

    atestado:                   Mapped["SolicitacaoAtestado"] = db.relationship("SolicitacaoAtestado", back_populates='devolucoes_atestados')
    devolucao:                  Mapped["Devolucao"] = db.relationship("Devolucao", back_populates='devolucoes_atestados')