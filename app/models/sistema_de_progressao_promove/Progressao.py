# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_progressao_promove.ProcessoPromove import ProcessoPromove
    from app.models.sistema_de_progressao_promove.Acelerador import Acelerador
    from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
    
# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Progressao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROGRESSOES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROCESSOS.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROCESSOS.
    nivel_atual:                    Mapped[str] = mapped_column(String(3)) # Coluna referente ao nivel atual do vinculo
    proximo_nivel:                  Mapped[str] = mapped_column(String(3)) # Coluna referente ao próximo nivel do vinculo
    status:                         Mapped[str] = mapped_column(String(50)) # Coluna de controle do fluxo do sistema
    pontos:                         Mapped[float] = mapped_column() # Coluna que guarda o total de pontuação do servidor
    pontos_excedentes:              Mapped[float] = mapped_column(nullable=True) # Coluna que guarda a pontuação excedente do servidor
    intersticio:                    Mapped[int] = mapped_column(nullable=True) # Coluna que guarda o intersticio "utilizado" na evolução em meses (18, 15 ou 12)
    dados_pessoais:                 Mapped[Optional[dict]] = mapped_column(db.JSON) # Guarda os dados pessoais do servidor e do chefe que no documento gerado no SEI
    portaria:                       Mapped[Optional[int]] = mapped_column(nullable=True) # Guarda a portaria concessória da progressão
    portaria_sei:                   Mapped[Optional[int]] = mapped_column(nullable=True) # Guarda o evento SEI da portaria concessória
    dt_portaria:                    Mapped[datetime] = mapped_column(nullable=True, default=None) # Data e hora da portaria
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id referente ao usuário que fez o cadastro da solicitação de progressão
    unidade_geradora_id:            Mapped[int] = mapped_column(nullable=True)
    unidade_encaminhamento_id:      Mapped[int] = mapped_column(nullable=True)
    bloco_assinatura_chefia:        Mapped[int] = mapped_column(nullable=True) # Id do bloco de assinatura em que os documentos foram inclusos para a chefia imediata assinar
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    dados_pessoais:                 Mapped[Optional[dict]] = mapped_column(db.JSON)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:            Mapped["Usuario"] = db.relationship("Usuario", back_populates='progressoes_promove')
    processo:           Mapped["ProcessoPromove"] = db.relationship("ProcessoPromove", back_populates='progressoes')
    aceleradores:       Mapped[List["Acelerador"]] = db.relationship("Acelerador", back_populates='progressao', cascade="all, delete-orphan")
    desempenho:         Mapped[List["Desempenho"]] = db.relationship("Desempenho", back_populates='progressao', cascade="all, delete-orphan")