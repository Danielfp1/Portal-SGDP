# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional, Text

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================
if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de ParametroSistema
# =================================================================================================================================================================

class ParametroSistema(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_PARAMETRO_SISTEMA'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    elemento:                       Mapped[Optional[int]] = mapped_column(String(1000)) # Elemento do sistema ao qual o parâmetro se refere.
    valor:                          Mapped[Optional[int]] = mapped_column(String(1000)) # Último valor salvo do parâmetro.
    usuario_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # ID do usuário que realizou a última alteração.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:            Mapped['Usuario'] = db.relationship("Usuario", back_populates='')