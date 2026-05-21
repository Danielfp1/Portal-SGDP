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
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
    from app.models.sistema_processo_seletivo_simplificado.SolicitacaoStatus import SolicitacaoStatus
    from app.models.base.Funcao import Funcao
    

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Solicitacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.id')) # Id referente ao processo seletivo provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.
    regiao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES.id')) # Id referente à região provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES.
    funcao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'), nullable=True) 
    regiao:                         Mapped[str] = mapped_column(String(100)) # Região a que se refere o candidato.
    processo_sei:                   Mapped[str] = mapped_column(String(255)) # Número do processo SEI relacionado.
    disciplina:                     Mapped[str] = mapped_column(String(100)) # Disciplina a que se refere o candidato.
    data_solicitacao:               Mapped[date] = mapped_column() # Data da solicitação.
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id'))
    status_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS.id'))
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação do analista.
    florescer:                      Mapped[bool] = mapped_column(server_default=db.false()) # Flag para diferenciar as solicitações de Goiânia e do Florescer
    ciranda:                        Mapped[bool] = mapped_column(server_default=db.false()) # Flag para diferenciar as solicitações do Ciranda da Arte
    carga_horaria:                  Mapped[Optional[int]] = mapped_column() # Carga horária em aulas semanais da solicitação.
    turno:                          Mapped[Optional[str]] = mapped_column(String(100)) # Turno da solicitação.
    motivo:                         Mapped[Optional[str]] = mapped_column(String(100)) # Motivo da solicitação.
    qtd_meses:                      Mapped[Optional[int]] = mapped_column() # Quantidade de meses que durará a licença informada.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.


# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='solicitacoes')
    regiao:                         Mapped["Regiao"] = db.relationship("Regiao", back_populates='solicitacoes')
    convocacoes:                    Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='solicitacao')
    processo_seletivo:              Mapped["ProcessoSeletivo"] = db.relationship("ProcessoSeletivo", back_populates='solicitacoes')
    status:                         Mapped["SolicitacaoStatus"] = db.relationship("SolicitacaoStatus", back_populates='solicitacoes')
    funcao:                         Mapped["Funcao"] = db.relationship("Funcao", back_populates='solicitacoes')                            