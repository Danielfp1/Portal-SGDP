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
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Referencia import Referencia

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class HistoricoGeaads(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_DOCUMENTOS_SEI_GEAADS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    processo:                       Mapped[Optional[int]] = mapped_column(String(255)) # Número do processo de posse.
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    verificado:                     Mapped[Optional[int]] = mapped_column(String(1)) # 0 Verificar, 1 Verificado.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    numero_portaria:                Mapped[Optional[int]] = mapped_column(String(10)) # N° Portaria Cadastrado pelo usuário
    processo_api:                   Mapped[Optional[int]] = mapped_column(String(255)) # N° do processo gerado via API service
    data_posse_sei:                 Mapped[Optional[date]] = mapped_column() # Data da Posse do SEI
    data_efetivo_sei:               Mapped[Optional[date]] = mapped_column() # Data Efetivo Exercício do SEI
    data_nomeacao_sei:              Mapped[Optional[date]] = mapped_column() # Data de Nomeação da Posse do SEI
    status:                         Mapped[Optional[str]] = mapped_column(String(255)) # Status do processo para fluxo do sistema.
    caminho_parecer:                Mapped[Optional[str]] = mapped_column(String(255)) # Caminho do parecer do processo.
    caminho_consolidado:            Mapped[Optional[str]] = mapped_column(String(255)) # Caminho do consolidado do processo.
    frase_termo_efetivo:            Mapped[Optional[str]] = mapped_column(String(255)) # Frase do consolidado do processo.
    frase_termo_posse:              Mapped[Optional[str]] = mapped_column(String(255)) # Caminho do consolidado do processo.
    numero_doc_termo_efetivo:       Mapped[Optional[str]] = mapped_column(String(255)) # Número do documento do termo de efetivo exercício.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='vinculo_geaads')
    referencia:         Mapped["Referencia"] = db.relationship("Referencia")