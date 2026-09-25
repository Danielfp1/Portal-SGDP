# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_AUDITORIAS
# =================================================================================================================================================================

class CadastroTerceirizado(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_CADASTRO_TERCEIRIZADO"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que registrou o registro na tabela
    servidor_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id")) # Id referente ao servidor que está autorizando o registro do seu atestado.
    obs:                            Mapped[str] = mapped_column(Text) # Campo reservado para informações a respeito da solicitação da autorização.
    data_solicitacao:               Mapped[date] = mapped_column() # Deixa registrado o dia em que foi solicitado a liberação
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                       Mapped["Servidor"] = db.relationship("Servidor", back_populates='cadastro_terceirizado')
    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='cadastros_terceirizado')