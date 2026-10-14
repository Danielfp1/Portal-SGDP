# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING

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

# =================================================================================================================================================================
# Model de Férias
# =================================================================================================================================================================

class Ferias(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_FERIAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Chave primária da tabela.
    vinculo_id:                 Mapped[str] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Descrição da função. Consulte em MDL > Manter Funções.
    inicio_aquisitivo:          Mapped[date] = mapped_column(nullable=True) # Inicio do período aquisitivo do servidor. Vazio na linha do vínculo inativo.
    fim_aquisitivo:             Mapped[date] = mapped_column(nullable=True) # Fim do período aquisitivo do servidor. Vazio na linha do vínculo inativo.
    inicio_gozo:                Mapped[date] = mapped_column(nullable=True) # Início do período de gozo do servidor.
    fim_gozo:                   Mapped[date] = mapped_column(nullable=True) # Fim do período de gozo do servidor.
    parcela:                    Mapped[int] = mapped_column() # # Coluna que referência qual a parcela de gozo das férias.
    dias:                       Mapped[int] = mapped_column(nullable=True)
    tipo:                       Mapped[str] = mapped_column(String(15), nullable=True) # Diz se a linha é um gozo de férias, uma indenização ou um vínculo inativo no RHNet: "Gozo", "Indenização" ou "inativo".
    processo:                   Mapped[str] = mapped_column(String(15), nullable=True) # Processo do histórico de indenização, quando o período foi indenizado.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                 Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='ferias')