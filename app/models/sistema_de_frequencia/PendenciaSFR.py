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
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class PendenciaSFR(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_PENDENCIAS_SFR"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))                          # Id referente ao servidor provido da tabela SGDP_SERVIDORES.
    tipo:                           Mapped[Optional[str]] = mapped_column(String(255))                                        # Tipo de solicitação. Inclusão, exclusão, escala dos vigias, etc.
    dados:                          Mapped[Optional[dict]] = mapped_column(db.JSON)                                           # Dados extraídos para análise.
    status:                         Mapped[Optional[str]] = mapped_column(String(255))                                        # Status da solicitação. Pendente, erro, atendida, etc.
    observacao:                     Mapped[Optional[str]] = mapped_column(String(500))                                        # Observações de erros durante a execução.
    observacao_para_afin:           Mapped[Optional[str]] = mapped_column(String(500))                                        # Observações para os afins visualizarem.
    usuario_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id'))  # Usuário que criou a solicitação.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)             # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)                                    # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                       Mapped["Servidor"] = db.relationship("Servidor", back_populates='pendencias_sfr')
    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='pendencias_sfr')
