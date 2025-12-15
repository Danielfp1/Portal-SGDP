# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        try:
            # Busca os contratos ativos
            vinculos = Vinculo\
                .vinculos_ativos()\
                .filter(or_(
                    Vinculo.situacao_vinculo == "Contratado Temporário",
                    Vinculo.situacao_vinculo == "CONTRATO TEMPORÁRIO"))\
                .all()

            # Insere nas inclusões
            for vinculo in vinculos:

                # Verifica se já existe
                contrato = Contrato.query.filter(vinculo.id == Contrato.vinculo_id).first()
                if contrato:
                    logging.info(f"Inclusão já encontrada para {vinculo.servidor.nome} - {vinculo.vinculo}")
                    continue
                
                if vinculo.servidor.nome == "HWERTON ANTONIO FERREIRA DA SILVA":
                    print("Pausa")

                # Pula os cargos de acerto
                if vinculo.cargo_id == 3129:
                    continue

                # Busca as chaves estrangeiras
                cargo = vinculo.cargo
                # vaga = VagaContrato.vagas_disponiveis(cargo_id=cargo.id).first() # TODO: Filtrar também pela unidade.
                
                modulacoes_ativas = vinculo.modulacoes_ativas
                if vinculo.modulacoes:
                    modulacao = modulacoes_ativas[0] if modulacoes_ativas else vinculo.modulacoes[-1]
                else:
                    continue

                vaga = VagaContrato.query\
                    .join(QuantitativoCargoContrato, QuantitativoCargoContrato.id == VagaContrato.quantitativo_id)\
                    .outerjoin(ControleVagaContrato, ControleVagaContrato.vaga_id == VagaContrato.id)\
                    .filter(
                            VagaContrato.unidade_id == modulacao.unidade_id, 
                            QuantitativoCargoContrato.cargo_id == cargo.id,
                            ControleVagaContrato.vaga_id.is_(None)
                        )\
                    .first()
                
                if not vaga:
                    vaga = VagaContrato.query\
                        .join(QuantitativoCargoContrato, QuantitativoCargoContrato.id == VagaContrato.quantitativo_id)\
                        .outerjoin(ControleVagaContrato, ControleVagaContrato.vaga_id == VagaContrato.id)\
                        .filter(
                                VagaContrato.unidade_id.is_(None), 
                                QuantitativoCargoContrato.cargo_id == cargo.id,
                                ControleVagaContrato.vaga_id.is_(None)
                            )\
                        .first()
                    
                if not vaga:
                    # Servidor não possui nenhum registro de modulação
                    continue

                # Cria o registro
                contrato = Contrato(
                    funcao_id=modulacao.funcao.id if vinculo.modulacoes else None,
                    unidade_id=modulacao.unidade.id if vinculo.modulacoes else None,
                    vinculo_id=vinculo.id,
                    cargo_id=cargo.id,
                    status_id=1,
                    ch_vencimento=modulacao.carga_horaria*5 if vinculo.modulacoes else None,
                    data_inicio=vinculo.data_inicio,
                    anexos={}
                )
                
                db.session.add(contrato)
                db.session.flush()

                controle_vaga = ControleVagaContrato(
                    contrato_id = contrato.id,
                    vaga_id = vaga.id,
                    data_inicio = vinculo.data_inicio
                )

                db.session.add(controle_vaga)

                # Envia as alterações para o banco
                db.session.commit()
                logging.info(f"Inclusão criada para {vinculo.servidor.nome} - {vinculo.vinculo}")
        except Exception as e:
            logging.info(f"Erro")
            