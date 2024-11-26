# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List
from datetime import date

# Imports de terceiros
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
    cpf:                            Mapped[str]
    nome:                           Mapped[str]
    nome_mae:                       Mapped[str]
    sexo:                           Mapped[str]
    rg:                             Mapped[str]
    email:                          Mapped[str]
    telefone_residencial:           Mapped[str]
    telefone_celular:               Mapped[str]
    data_nascimento:                Mapped[date]
    municipio_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id'))
    disciplina:                     Mapped[str]
    tipo_formacao:                  Mapped[str]
    pontuacao_formacao:             Mapped[float]
    pontuacao_curso_complementar:   Mapped[float]
    pontuacao_experiencia:          Mapped[float]
    pontuacao_total:                Mapped[float]
    concorrencia:                   Mapped[str]
    posicao_ampla_concorrencia:     Mapped[int]
    posicao_sistema_cotas:          Mapped[int]
    situacao:                       Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo:                       Mapped["Processo"] = db.relationship("Processo", back_populates='inscricoes')
    municipio:                      Mapped["Municipio"] = db.relationship("Municipio", back_populates='inscricoes')
    convocacoes:                    Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='inscricao')
    documentos:                     Mapped[List["Documento"]] = db.relationship("Documento", back_populates='inscricao')