# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List, Optional
from datetime import date, datetime

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
    from app.models.base.Municipio import Municipio
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Documento import Documento

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Inscricao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.id'))
    cpf:                            Mapped[str] = mapped_column(String(14)) # CPF do candidato.
    nome:                           Mapped[str] = mapped_column(String(100)) # Nome do candidato.
    nome_mae:                       Mapped[str] = mapped_column(String(100)) # Nome da mãe do candidato.
    sexo:                           Mapped[str] = mapped_column(String(20)) # Sexo do candidato.
    rg:                             Mapped[str] = mapped_column(String(20)) # RG do candidato.
    email:                          Mapped[Optional[str]] = mapped_column(String(100)) # E-mail do candidato.
    telefone_residencial:           Mapped[Optional[str]] = mapped_column(String(20)) # Telefone residencial do candidato.
    telefone_celular:               Mapped[Optional[str]] = mapped_column(String(20)) # Telefone celular do candidato.
    data_nascimento:                Mapped[date] = mapped_column() # Data de nascimento do candidato é utilizada como critério de desempate.
    municipio_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id'))
    disciplina:                     Mapped[str] = mapped_column(String(100)) # Disciplina que o candidato se inscreveu.
    tipo_formacao:                  Mapped[Optional[str]] = mapped_column(String(50)) # Tipo de formação do candidato. Exemplo: Licenciatura, Bacharelado.
    pontuacao_formacao:             Mapped[Optional[float]] = mapped_column() # Pontuação da formação do candidato.
    pontuacao_curso_complementar:   Mapped[Optional[float]] = mapped_column() # Pontuação do curso complementar do candidato.
    pontuacao_experiencia:          Mapped[Optional[float]] = mapped_column() # Pontuação da experiência do candidato.
    pontuacao_total:                Mapped[Optional[float]] = mapped_column() # Pontuação total do candidato.
    concorrencia:                   Mapped[str] = mapped_column(String(50)) # Tipo de concorrência do candidato. Exemplo: Ampla concorrência, PCD, recém-formado.
    posicao_ampla_concorrencia:     Mapped[Optional[int]] = mapped_column() # Posição do candidato na ampla concorrência.
    posicao_sistema_cotas:          Mapped[Optional[int]] = mapped_column() # Posição do candidato no sistema de cotas.
    situacao:                       Mapped[Optional[str]] = mapped_column(String(50)) # Situação da inscrição. Exemplo: Habilitado(a) ou NULL.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_seletivo:              Mapped["Processo"] = db.relationship("Processo", back_populates='inscricoes')
    municipio:                      Mapped["Municipio"] = db.relationship("Municipio", back_populates='inscricoes')
    convocacoes:                    Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='inscricao')
    documentos:                     Mapped[List["Documento"]] = db.relationship("Documento", back_populates='inscricao')