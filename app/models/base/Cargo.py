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
    from app.models.base.CargoGrupo import CargoGrupo
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_inclusao.Vaga import Vaga
    # from app.models.sistema_de_fcs.Historico_Vaga import Historico_Vagas
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class Cargo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True) # Código do cargo. Consultar no RHNET > Cadastro > Cargo.
    descricao:              Mapped[str] = mapped_column(String(255)) # Descrição do cargo. Consultar no RHNET > Cadastro > Cargo.
    cargos_grupos_id:       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS_GRUPOS.id')) # Id referente ao registro de SGDP_GRUPOS_CARGOS. Consultar no RHNET > Cadastro > Cargo.
    estrutura_salarial:     Mapped[str] = mapped_column(String(255)) # Estrutura salarial. Consultar no RHNET > Cadastro > Cargo.
    jornada_de_trabalho:    Mapped[str] = mapped_column(String(50)) # Jornada de trabalho do cargo. Consultar no RHNET > Cadastro > Cargo.
    simbolo:                Mapped[str] = mapped_column(String(25)) # Símbolo do cargo. Consultar no RHNET > Cadastro > Cargo.
    data_de_extincao:       Mapped[Optional[date]] = mapped_column() # Data de extinção do cargo. Consultar no RHNET > Cadastro > Cargo.
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    cargo_grupo:                      Mapped["CargoGrupo"] = db.relationship("CargoGrupo", back_populates='cargos')
    vinculos:                         Mapped[List["Vinculo"]] = db.relationship("Vinculo", back_populates='cargo')
    # historico_vagas:                  Mapped[List["Historico_Vagas"]] = db.relationship("Historico_Vagas", back_populates='cargo')
    contratos:                        Mapped[List["Contrato"]] = db.relationship("Contrato", back_populates='cargo')
    cargas_horarias_referencias:      Mapped[List["CargaHorariaReferencia"]] = db.relationship("CargaHorariaReferencia", back_populates='cargo')