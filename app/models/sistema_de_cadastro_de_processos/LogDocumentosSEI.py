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
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de LogDocumentosSEI
# =================================================================================================================================================================

class LogDocumentosSEI(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_LOG_DOCUMENTOS_SEI'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id')) # Id referente ao servidor provido da tabela SGDP_SERVIDORES.
    processo:                       Mapped[Optional[int]] = mapped_column(String(255)) # Número do processo SEI
    evento:                         Mapped[Optional[int]] = mapped_column(String(25)) # Evento(s) do(s) documento(s) gerado(s)
    unidade:                        Mapped[Optional[str]] = mapped_column(String(255)) # Unidade responsável pelo processo SEI
    documento_gerado:               Mapped[Optional[str]] = mapped_column(String(255)) # Tipo do documento SEI (Apostila, Cálculo CH, Portaria)
    conteudo_documento:             Mapped[Optional[dict]] = mapped_column(db.JSON) # Conteúdo do(s) documento(s) gerado(s)
    bloco_interno:                  Mapped[Optional[int]] = mapped_column(String(25)) # Bloco que o processo foi enviado
    status:                         Mapped[Optional[str]] = mapped_column(String(255)) # Status do processo (último documento gerado)
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    link_acesso:                    Mapped[Optional[str]] = mapped_column(String(255)) # Link de acesso ao documento gerado
    bloco_assinatura:               Mapped[Optional[int]] = mapped_column(String(25)) # Bloco onde o documento foi assinado (caso seja necessário assinatura)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:           Mapped["Usuario"] = db.relationship('Usuario', back_populates='processo_log')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {"id": self.id, "usuario_id": self.usuario_id, "atualizado_em": self.atualizado_em, "criado_em": self.criado_em}