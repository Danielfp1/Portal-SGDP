# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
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
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de Unidade
# =================================================================================================================================================================

class Estabelecimento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_GESTAO_RISCOS_ESTABELECIMENTOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    unidade_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Id referente à unidade provida da tabela SGDP_UNIDADES.
    tipo_logradouro:            Mapped[Optional[str]] = mapped_column(String(100)) # Tipo do logradouro, ex.: "Rua", "Avenida", etc.
    logradouro:                 Mapped[Optional[str]] = mapped_column(String(255)) # Nome do logradouro, ex.: "Rua das Flores".
    numero:                     Mapped[Optional[str]] = mapped_column(String(100)) # Número do estabelecimento, ex.: "123".
    complemento:                Mapped[Optional[str]] = mapped_column(String(100)) # Complemento do endereço, ex.: "Apto 101".
    bairro:                     Mapped[Optional[str]] = mapped_column(String(100)) # Bairro do estabelecimento, ex.: "Centro".
    cep:                        Mapped[Optional[str]] = mapped_column(String(100)) # CEP do estabelecimento, ex.: "12345-678".
    quadra:                     Mapped[Optional[str]] = mapped_column(String(100)) # Quadra do estabelecimento, ex.: "Qd 10".
    lote:                       Mapped[Optional[str]] = mapped_column(String(100)) # Lote do estabelecimento, ex.: "L 10".
    municipio:                  Mapped[Optional[str]] = mapped_column(String(100)) # Cidade do estabelecimento, ex.: "Goiânia".
    codigo_sgg:                 Mapped[Optional[str]] = mapped_column(String(100)) # Código do estabelecimento no sistema SGG.
    codigo_rh:                  Mapped[Optional[str]] = mapped_column(String(100)) # Outro código (Não é o código do SEI).
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:       Mapped["Unidade"] = db.relationship("Unidade", back_populates='estabelecimentos')
