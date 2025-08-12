# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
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
    from app.models.base.RubricaGrupo import RubricaGrupo
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas


# =================================================================================================================================================================
# Model de Rubrica
# =================================================================================================================================================================

class Rubrica(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True) # Código da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    grupo_rubricas_id:  Mapped[int] = mapped_column(db.ForeignKey('SGDP_RUBRICAS_GRUPOS.id')) # Id referente ao grupo de rubricas provido da tabela SGDP_RUBRICAS_GRUPOS.
    nome_abreviado:     Mapped[str] = mapped_column(String(100)) # Nome abreviado da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    classe:             Mapped[str] = mapped_column(String(50)) # Classe da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    tipo:               Mapped[str] = mapped_column(String(50)) # Tipo da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    data_inclusao:      Mapped[date] = mapped_column() # Data de início da vigência da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    status:             Mapped[str] = mapped_column(String(50)) # Status da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    grupo_rubrica:     Mapped["RubricaGrupo"] = db.relationship("RubricaGrupo", back_populates='rubricas')
    rubricas_vinculos: Mapped[List["RubricaVinculo"]] = db.relationship("RubricaVinculo", back_populates='rubrica')
    fcs_ramificadas:      Mapped["FCsRamificadas"] = db.relationship("FCsRamificadas", back_populates='rubrica_fc')
