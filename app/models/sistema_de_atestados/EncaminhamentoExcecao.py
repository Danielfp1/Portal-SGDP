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

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS_EXCECOES
# =================================================================================================================================================================

class EncaminhamentoExcecao(db.Model):
    # Nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS_EXCECOES"
    
    # Colunas da tabela
    id:             Mapped[int] = mapped_column(primary_key=True)
    unidade_id:     Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"), nullable=True)  # Unidade de destino do atestado que não segue o encaminhamento padrão.
    vinculo_id:     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Vínculo do usuário que não segue o encaminhamento padrão.
    criado_em:      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:        Mapped["Unidade"] = db.relationship("Unidade", back_populates="encaminhamentos_excecoes")
    vinculo:        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates="encaminhamento_excecao")