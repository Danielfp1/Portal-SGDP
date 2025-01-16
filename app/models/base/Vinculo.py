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
    from app.models.base.Servidor import Servidor
    from app.models.base.Cargo import Cargo
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Aula import Aula
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_de_gratificacao_formacao_avancada.ProcessoVinculo import ProcessoVinculo

# =================================================================================================================================================================
# Model de Vinculo
# =================================================================================================================================================================

class Vinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS'

    # Define as colunas da tabela
    id:                           Mapped[int] = mapped_column(primary_key=True)
    vinculo:                      Mapped[Optional[int]] = mapped_column() # Número do vínculo. É opcional devido aos estagiários e servidores de outros órgãos que não temos acesso ao número do vínculo.
    servidor_id:                  Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao servidor da tabela SGDP_SERVIDORES.
    cargo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) # Id referente ao cargo da tabela SGDP_CARGOS.
    situacao_vinculo:             Mapped[Optional[str]] = mapped_column(String(50)) # Descrição da situação do vínculo.
    data_inicio:                  Mapped[Optional[date]] = mapped_column() # Data de inclusão do vínculo.
    data_fim:                     Mapped[Optional[date]] = mapped_column() # Data de exclusão do vínculo.
    atualizado_em:                Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                    Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                     Mapped["Servidor"] = db.relationship("Servidor", back_populates='vinculos')
    cargo:                        Mapped["Cargo"] = db.relationship("Cargo", back_populates='vinculos')
    modulacoes:                   Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='vinculo')
    aulas:                        Mapped[List["Aula"]] = db.relationship("Aula", back_populates='vinculo')
    rubricas_vinculos:            Mapped[List["RubricaVinculo"]] = db.relationship("RubricaVinculo", back_populates='vinculo')
    logs_vinculo:                 Mapped[List["SistemaAtualizacaoBancoLogVinculo"]] = db.relationship("SistemaAtualizacaoBancoLogVinculo", back_populates='vinculo')
    convocacoes:                  Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='vinculo')
    processo_formacao_avancada_vinculo: Mapped["ProcessoVinculo"] = db.relationship("ProcessoVinculo", back_populates='vinculo')