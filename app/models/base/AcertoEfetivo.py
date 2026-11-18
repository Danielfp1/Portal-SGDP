# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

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
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.AcertoTipos import AcertoTipos

# =================================================================================================================================================================
# Model de Funcao
# =================================================================================================================================================================

class AcertoEfetivo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ACERTOS_EFETIVOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Código do acerto efetivo. Consulte em MDL > Manter Acertos Efetivos.
    referencia:                 Mapped[str] = mapped_column(String(100)) # Descrição do acerto efetivo. Consulte em MDL > Manter Acertos Efetivos.
    vinculo_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    acerto_tipo_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_ACERTOS_TIPOS.id")) # Id referente ao tipo de acerto provido da tabela SGDP_ACERTOS_TIPOS.
    usuario_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que cadastrou o acerto efetivo. Consulte em MDL > Manter Usuários.
    detalhes:                   Mapped[Optional[dict]] = mapped_column(db.JSON) # Dados cadastrados pelo usuário.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:            Mapped['Usuario'] = db.relationship("Usuario", back_populates='acertos_efetivos')
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='acertos_efetivos')
    acerto_tipo:        Mapped["AcertoTipos"] = db.relationship("AcertoTipos", back_populates='acertos_efetivos')
