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
    from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class TabelaSuperintendente(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_TABELA_SUPERINTENDENTE'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_gp_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_PROCESSOS_GOIASPREV.id"))
    unidade:                        Mapped[Optional[str]] = mapped_column(String(255)) # Nome do interessado no SEI.
    status:                         Mapped[Optional[str]] = mapped_column(String(255)) # Categoriza a situação de finalização do servidor no RHnet.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    novo_processo:                  Mapped[bool] = mapped_column(server_default=db.false()) # 0 Verifiquei que é novo, 1 É novo.
    ciente_usuario:                 Mapped[Optional[str]] = mapped_column(String(1000)) # Registra o usuario_id do usuário que marcou ciência do processo novo.
    status_lp:                      Mapped[Optional[str]] = mapped_column(String(255)) # Categoriza a situação de Licença-Prêmio do servidor.
    ocorrencias_finalizadas:        Mapped[Optional[dict]] = mapped_column(db.JSON) # Registra as ocorrências_id das ocorrências finalizadas.
    situacao_pagamento:             Mapped[Optional[str]] = mapped_column(String(255)) # Bloqueado ou NULL

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_gp:                    Mapped["ProcessosGoiasprev"] = db.relationship("ProcessosGoiasprev", back_populates='processo_superintendente')