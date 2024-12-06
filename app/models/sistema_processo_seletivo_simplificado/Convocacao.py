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
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.sistema_processo_seletivo_simplificado.Documento import Documento
    from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Convocacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    inscricao_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.id')) # Id referente à inscrição provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.
    solicitacao_id:                 Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES.id')) # Id referente à solicitação provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES.
    data_convocacao:                Mapped[Optional[date]] = mapped_column() # Data da convocação.
    status_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS.id')) # Status da convocação provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS.
    documento_id:                   Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS.id')) # Id referente ao documento provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS.
    data_inicio_impedimento:        Mapped[Optional[date]] = mapped_column() # Data de início do impedimento, se houver, relacionado ao documento_id.
    data_fim_impedimento:           Mapped[Optional[date]] = mapped_column() # Data de fim do impedimento, se houver, relacionado ao documento_id.
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Vínculo em que o candidato foi inserido provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_VINCULOS.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    inscricao:                      Mapped["Inscricao"] = db.relationship("Inscricao", back_populates='convocacoes')
    solicitacao:                    Mapped["Solicitacao"] = db.relationship("Solicitacao", back_populates='convocacoes')
    documento:                      Mapped["Documento"] = db.relationship("Documento", back_populates='convocacao')
    status:                         Mapped["ConvocacaoStatus"] = db.relationship("ConvocacaoStatus", back_populates='convocacoes')
    vinculo:                        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='convocacoes')

