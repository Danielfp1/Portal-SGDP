# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS_VINCULOS
# =================================================================================================================================================================

class EncaminhamentoVinculo(db.Model):
    # Nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS_VINCULOS"
    
    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    encaminhamento_id:              Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS.id")) # Id referente ao encaminhamento vindo da tabela SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS.
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    encaminhamento:                 Mapped["Encaminhamento"] = db.relationship("Encaminhamento", back_populates='encaminhamento_vinculos')
    vinculo:                        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='vinculo_encaminhamentos')