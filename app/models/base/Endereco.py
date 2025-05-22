# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor

# =================================================================================================================================================================
# Model de Endereco
# =================================================================================================================================================================

class Endereco(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ENDERECOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao servidor da tabela SGDP_SERVIDORES.
    tipo_logradouro:            Mapped[Optional[str]] = mapped_column(String(50))
    nome_logradouro:            Mapped[Optional[str]] = mapped_column(String(255))
    informacao_complementar:    Mapped[Optional[str]] = mapped_column(String(255))
    numero_imovel:              Mapped[Optional[str]] = mapped_column(String(10))
    quadra:                     Mapped[Optional[str]] = mapped_column(String(10))
    lote:                       Mapped[Optional[str]] = mapped_column(String(20))
    bairro:                     Mapped[Optional[str]] = mapped_column(String(100))
    municipio:                  Mapped[Optional[str]] = mapped_column(String(50))
    uf:                         Mapped[Optional[str]] = mapped_column(String(2))
    cep:                        Mapped[Optional[str]] = mapped_column(String(10))
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                   Mapped["Servidor"] = db.relationship("Servidor", back_populates='enderecos')