# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    from app.models.base.Unidade import Unidade
    from app.models.base.Ocorrencia import Ocorrencia

# =================================================================================================================================================================
# Model de CargoComissao
# =================================================================================================================================================================

class CargoComissao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS_COMISSOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Chave estrangeira para a tabela de Vinculos.
    cargo_id:                       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) # Chave estrangeira para a tabela de Cargos.
    unidade_id:                     Mapped[int] = mapped_column()
    vinculo_efetivo:                Mapped[bool] = mapped_column(nullable=True) # Se o cargo em comissão é com vínculo efetivo. 
    data_nomeacao:                  Mapped[Optional[date]] = mapped_column() # Data de nomeação do cargo em comissão.
    data_inicio:                    Mapped[Optional[date]] = mapped_column() # Data de início do cargo em comissão.
    data_fim:                       Mapped[Optional[date]] = mapped_column() # Data de fim do cargo em comissão.
    ocorrencia_inicio_id_rhnet:     Mapped[Optional[int]] = mapped_column()  # Ocorrência de início/nomeação no RHNet.
    ocorrencia_fim_id_rhnet:        Mapped[Optional[int]] = mapped_column()  # Ocorrência de exoneração no RHNet.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='cargos_comissoes')
    cargo:                          Mapped["Cargo"] = db.relationship("Cargo", back_populates='cargos_comissoes')