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
    from app.models.sistema_de_gratificacao_formacao_avancada.ProcessoVinculo import ProcessoVinculo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Processo(db.Model):
    # Define o nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo:                       Mapped[str] = mapped_column(String(15)) # Número do processo.
    documento_concessao:            Mapped[str] = mapped_column(String(15), nullable=True) # Número do documento de concessão.
    documento_requerimento:         Mapped[str] = mapped_column(String(15)) # Número do documento de requerimento.
    documento_parecer:              Mapped[Optional[str]] = mapped_column(String(15)) # Número do documento de parecer.
    tipo_diploma:                   Mapped[str] = mapped_column(String(15)) # Tipo do diploma apresentado pelo servidor (estrangeiro ou nacional).
    observacao:                     Mapped[str] = mapped_column(String(255), nullable=True) # Observação do processo.
    porcentagem:                    Mapped[str] = mapped_column(String(3))  # Porcentagem da gratificação.
    resposta_comissao:              Mapped[str] = mapped_column(String(255)) # Resposta da automação no SEI.
    resposta_sei_comunicado:        Mapped[str] = mapped_column(String(255), nullable=True) # Resposta da automação no SEI.
    resposta_sei_parecer:           Mapped[str] = mapped_column(String(255), nullable=True) # Resposta da automação no SEI.
    resposta_sei_concessao:         Mapped[str] = mapped_column(String(255), nullable=True) # Resposta da automação no SEI.
    resposta_rhnet:                 Mapped[str] = mapped_column(String(255), nullable=True) # Resposta da automação no RHNet.
    nome_instituicao:               Mapped[str] = mapped_column(String(255)) # Nome da instituicao de ensino superior.
    nome_curso:                     Mapped[str] = mapped_column(String(255)) # Nome do curso realizado.
    programa_pos_graduacao:         Mapped[str] = mapped_column(String(255)) # Nome do programa da pós graduação.
    data_conclusao_graduacao:       Mapped[datetime] = mapped_column() # Data em que foi concluído o curso.
    data_reconhecimento_graduacao:  Mapped[datetime] = mapped_column(nullable=True) # Data em que o diploma foi reconhecido no Brasil.
    area_conhecimento:              Mapped[str] = mapped_column(String(255)) # Área de formação do curso.
    status:                         Mapped[str] = mapped_column(String(255)) # Status do processo.
    ref_pagamento:                  Mapped[str] = mapped_column(String(6), nullable=True) # Referência de pagamento do processo.
    anotacoes:                      Mapped[Optional[str]] = mapped_column(String(255)) # Anotações sobre o status do processo adicionados manualmente.
    ataulizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_formacao_avancada_vinculos: Mapped[List["ProcessoVinculo"]] = db.relationship("ProcessoVinculo", back_populates='processo')