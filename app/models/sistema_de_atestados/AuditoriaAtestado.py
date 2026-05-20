# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_AUDITORIA_ATESTADO
# =================================================================================================================================================================

class AuditoriaAtestado(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_AUDITORIA_ATESTADO"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que criou a justificativa, provido da tabela SGDP_SISTEMA_ACESSOS_USUARIOS.
    solicitacao_atestado_id:        Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS.
    info:                           Mapped[str] = mapped_column(String(100)) # Informação sobre ação geradora do log.
    dado_anterior:                  Mapped[dict] = mapped_column(db.JSON) # Objeto antes da modificação.
    dado_novo:                      Mapped[dict] = mapped_column(db.JSON) # Objeto após modificação.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    solicitacao_atestado:       Mapped["SolicitacaoAtestado"] = db.relationship("SolicitacaoAtestado", back_populates='auditorias')
    usuario:                    Mapped["Usuario"] = db.relationship("Usuario", back_populates='auditorias_atestados')