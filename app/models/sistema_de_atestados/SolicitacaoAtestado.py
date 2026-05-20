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
    from app.models.sistema_de_atestados.SolicitacaoAtestadoVinculo import SolicitacaoAtestadoVinculo
    from app.models.sistema_de_atestados.JustificativaAtestado import JustificativaAtestado
    from app.models.sistema_de_atestados.AuditoriaAtestado import AuditoriaAtestado
    from app.models.base.Referencia import Referencia

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS
# =================================================================================================================================================================

class SolicitacaoAtestado(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_SOLICITACOES_ATESTADOS"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    folha_referencia_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"), nullable=True) # Id referente a folha de referência atual
    categoria:                      Mapped[str] = mapped_column(String(50)) # Categoria do atestado (acompanhemento familiar, médico, comparecimento).
    parentesco:                     Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # Parentesco do beneficiário do atestado com o servidor, caso o atestado seja de acompanhamento familiar.
    codigo_ocorrencia:              Mapped[int] = mapped_column() # Código de ocorrência do atestado, referente ao tipo de atestado.
    data_inicio:                    Mapped[date] = mapped_column() # Data de início do atestado.
    horas:                          Mapped[int] = mapped_column() # Quantidade de horas do atestado.
    status:                         Mapped[str] = mapped_column(String(20)) # Status do atestado (Devolvido Indeferido, Devolvido Pendente Complemento, Análise Chefia, Análise Superintendência, Análise Folha, Aguardando Lançamento, Atestado Lançado RHNet).
    caminho_atestado:               Mapped[str] = mapped_column(String(255)) # Caminho do arquivo do atestado.
    caminho_parentesco:             Mapped[Optional[str]] = mapped_column(String(255), nullable=True) # Caminho do arquivo do parentesco.
    entrega_fora_do_prazo:          Mapped[bool] = mapped_column(server_default=db.false()) # Flag para definir se o atestado foi cadastrado fora do prazo
    resposta_lancamento:            Mapped[Optional[str]] = mapped_column(String(255), nullable=True) # Coluna para controle da automação
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    
# =================================================================================================================================================================
# Relacionamentos com outras tabelas
# =================================================================================================================================================================

    referencia:                     Mapped["Referencia"] = db.relationship("Referencia", back_populates='solicitacoes_atestados')
    solicitacao_atestado_vinculos:  Mapped[List["SolicitacaoAtestadoVinculo"]] = db.relationship("SolicitacaoAtestadoVinculo", back_populates='solicitacao_atestado')
    justificativas:                 Mapped[List["JustificativaAtestado"]] = db.relationship("JustificativaAtestado", back_populates='solicitacao_atestado')
    auditorias:                     Mapped[List["AuditoriaAtestado"]] = db.relationship("AuditoriaAtestado", back_populates='solicitacao_atestado')