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
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_COMPARACOES_ACESSOS
# =================================================================================================================================================================

class AcessosCRE(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_COMPARACOES_ACESSOS"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que criou a justificativa, provido da tabela SGDP_SISTEMA_ACESSOS_USUARIOS.
    cre_id:                         Mapped[int] = mapped_column(db.ForeignKey("SGDP_COORDENACOES_REGIONAIS.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_COMPARACOES_CRE.
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id")) # Id da unidade do usuário da tabela SGDP_UNIDADES.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='acessos_cre')
    cre:                            Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='acessos_cre')
    unidade:                        Mapped["Unidade"] = db.relationship("Unidade", back_populates='acessos_cre')