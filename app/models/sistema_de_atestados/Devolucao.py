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
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_atestados.DevolucaoAtestado import DevolucaoAtestado

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_DEVOLUCOES
# =================================================================================================================================================================

class Devolucao(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_DEVOLUCOES"

    # Colunas da tabela
    id:                                         Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS
    usuario_id:                                 Mapped[Optional[str]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"), nullable=True) # Informa qual o id do usuário realizou o lançamento
    referencia_id:                              Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"), nullable=True) # Folha de pagamento de referência da devolução
    detalhes_devolucao:                         Mapped[Optional[Dict[str, Any]]] = mapped_column(db.JSON, nullable=True) # Coluna para controle do lancamento.
    status:                                     Mapped[str] = mapped_column(String(50), server_default="aguardando") # Status do lançamento da devolução.
    criado_em:                                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    
# =================================================================================================================================================================
# Relacionamentos com outras tabelas
# =================================================================================================================================================================

    vinculo:                                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='devolucoes')
    usuario:                                    Mapped["Usuario"] = db.relationship("Usuario", back_populates='devolucoes')
    referencia:                                 Mapped["Referencia"] = db.relationship("Referencia", back_populates='devolucoes')
    devolucoes_atestados:                       Mapped[List["DevolucaoAtestado"]] = db.relationship("DevolucaoAtestado", back_populates='devolucao')