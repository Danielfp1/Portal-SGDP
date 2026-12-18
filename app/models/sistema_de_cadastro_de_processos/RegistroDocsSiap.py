# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, Integer, DateTime, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class RegistroDocsSiap(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_REGISTRO_DOCS_SIAP'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    bloco_origem:           Mapped[int] = mapped_column(Integer, nullable=False)
    tipo_processo:          Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    nro_processo:           Mapped[int] = mapped_column(BigInteger, nullable=False)
    doc_formatado:          Mapped[int] = mapped_column(Integer, nullable=False)
    num_tce:                Mapped[int] = mapped_column(Integer, nullable=False)
    anotacao:               Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    responsavel:            Mapped[Optional[str]] = mapped_column(String(128), nullable=False)
    usuario_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que cadastrou o acerto efetivo. Consulte em MDL > Manter Usuários.
    dt_siap:                Mapped[datetime] = mapped_column(DateTime, nullable=False)
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, nullable=False) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now, nullable=False) # Data e hora da criação do registro.



    usuario:                Mapped['Usuario'] = db.relationship("Usuario", back_populates='registros_docs_siap')
