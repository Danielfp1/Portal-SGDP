# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
    
# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_atestados.SolicitacaoVinculo import SolicitacaoVinculo
    from app.models.sistema_de_atestados.Justificativa import Justificativa
    from app.models.sistema_de_atestados.Auditoria import Auditoria
    from app.models.base.Referencia import Referencia

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_SOLICITACOES
# =================================================================================================================================================================

class SolicitacaoAtestado(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_SOLICITACOES"

    # Colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    folha_referencia_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"), nullable=True) # Id referente a folha de referência atual
    categoria:                      Mapped[str] = mapped_column(String(50)) # Categoria do atestado (acompanhemento familiar, médico, comparecimento).
    parentesco:                     Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # Parentesco do beneficiário do atestado com o servidor, caso o atestado seja de acompanhamento familiar.
    codigo_ocorrencia:              Mapped[int] = mapped_column() # Código de ocorrência do atestado, referente ao tipo de atestado.
    nome_profissional:              Mapped[str] = mapped_column(String(255), server_default=text("'-'")) # Nome do profissional responsável pelo atestado
    registro_profissional:          Mapped[str] = mapped_column(String(50), server_default=text("'-'")) # Registro do profissional no Conselho Regional (CRM, CRO, CRP, RQE, etc.)
    especializacao:                 Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # Especialização do profissional
    data_consulta:                  Mapped[date] = mapped_column(server_default=text("GETDATE()")) # Data de realização da consulta
    data_inicio:                    Mapped[date] = mapped_column() # Data de início do atestado.
    tempo_de_atestado:              Mapped[int] = mapped_column() # Tempo de duração do atestado (em dias ou horas).
    tipo_periodo:                   Mapped[str] = mapped_column() # Define o tipo de período a que tempo_de_atestado se refere (dias ou horas).
<<<<<<< HEAD
    status:                         Mapped[str] = mapped_column(String(20)) # Status do atestado (Solicitado, Análise, Análise Folha, Indeferido, Devolvido, Aguardando Lançamento, Lançado RHNet).
    unidade_analise_mdl:            Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # MDL da unidade onde a solicitação se encontra para análise.
=======
    status:                         Mapped[str] = mapped_column(String(20)) # Status do atestado (Devolvido Indeferido, Devolvido Pendente Complemento, Análise Chefia, Análise Superintendência, Análise Folha, Aguardando Lançamento, Atestado Lançado RHNet).
<<<<<<< HEAD
    caminho_atestado:               Mapped[str] = mapped_column(String(255)) # Caminho do arquivo do atestado.
    caminho_parentesco:             Mapped[Optional[str]] = mapped_column(String(255), nullable=True) # Caminho do arquivo do parentesco.
>>>>>>> cb1cb84b (feat(Sistema de Atestados): Alteração na tabela SGDP_SISTEMA_ATESTADOS_SOLICITACOES)
=======
    unidade_analise_mdl:            Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # MDL da unidade onde a solicitação se encontra para análise.
>>>>>>> 3c95625e (fix model)
    entrega_fora_do_prazo:          Mapped[bool] = mapped_column(server_default=db.false()) # Flag para definir se o atestado foi cadastrado fora do prazo
    resposta_lancamento:            Mapped[Optional[str]] = mapped_column(String(255), nullable=True) # Coluna para controle da automação
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    
# =================================================================================================================================================================
# Relacionamentos com outras tabelas
# =================================================================================================================================================================

    referencia:                     Mapped["Referencia"] = db.relationship("Referencia", back_populates='solicitacoes')
    solicitacao_vinculos:           Mapped[List["SolicitacaoVinculo"]] = db.relationship("SolicitacaoVinculo", back_populates='solicitacao')
    justificativas:                 Mapped[List["Justificativa"]] = db.relationship("Justificativa", back_populates='solicitacao')
    auditorias:                     Mapped[List["Auditoria"]] = db.relationship("Auditoria", back_populates='solicitacao')