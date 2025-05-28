# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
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
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
    from app.models.sistema_de_declaracoes_da_suponto.DeclaracaoSUPONTO import DeclaracaoSUPONTO

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class DeclaracaoSUPONTO(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DECLARACOES_SUPONTO_DECLARACOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CADASTRO_PROCESSOS_PROCESSOS.id')) # Id do processo relacionado à declaração.
    email:                          Mapped[str] = mapped_column(String(255)) # Email do servidor.
    numero_declaracao:              Mapped[Optional[int]] = mapped_column()  
    declaracao_id:                  Mapped[Optional[int]] = mapped_column()
    ficha_financeira_id:            Mapped[Optional[int]] = mapped_column()
    numero_ficha_financeira:        Mapped[Optional[int]] = mapped_column()
    email_id:                       Mapped[Optional[int]] = mapped_column()
    numero_email:                   Mapped[Optional[int]] = mapped_column()
    situacao:                       Mapped[str] = mapped_column(String(255)) # Situação da declaração.
    excluido:                       Mapped[bool] = mapped_column(default=False, server_default=db.false()) # Flag para indicar que o registro foi excluído.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo:                       Mapped['CadastroProcesso'] = db.relationship('CadastroProcesso', back_populates='declaracoes_suponto') # Relacionamento com a tabela SGDP_SISTEMA_CADASTRO_PROCESSOS_PROCESSOS.