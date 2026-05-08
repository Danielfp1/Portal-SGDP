# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para inserir os vínculos de servidores na tabela de vinculos ferias coletivas."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros 
from sqlalchemy import or_, delete
import pandas as pd

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
from app.models.base.Funcao import Funcao
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade
from app.models.base.Servidor import Servidor
from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def inserir_vinculos():
    try:
        # Somente pelo cargo pois pode ser que o servidor não esteja modulado

        # Cargos que tem direito a férias coletivas
        cargos = [1,1838,1906,2,2175,2194,2304,2329,2403,2406,2416,2433,2548,2580,2611,2684,2690,2692,2753,2770,2804,2959,3,3018,3163,3165,3168,3289,3290,3420,3438,3448,3581,3584,4,458,491,5,516,6,7,8,898,967,968,515,3879,3736]

        # Faz a consulta com os vinculos que tem direito a férias coletivas
        query = Vinculo.query\
            .join(Cargo, Cargo.id == Vinculo.cargo_id)\
            .filter(Cargo.id.in_(cargos), or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= datetime.now())).all()
        
        # Insere em uma lista de VinculosFeriasColetivas os vínculos que tem direito a férias coletivas
        vinculos_ferias_coletivas = [
            VinculosFeriasColetivas(
                vinculo_id = vinculo.id,
                ano = datetime.now().year,
                analise_inicial = False,
                analise_cre = False,
                analise_final = False,
                status = "PENDENTE CRE",
                gozo_antecipado = False
            )
            for vinculo in query
        ]
        
        # Adciona os vínculos na sessão do banco de dados
        db.session.add_all(vinculos_ferias_coletivas) 
        db.session.commit()

        print("Vínculos inseridos com sucesso!")
    except Exception as e:
        # Caso ocorra algum erro, desfaz as alterações no banco de dados
        db.session.rollback()

        # loga o erro no terminal
        logging.error(f"Erro ao inserir os vinculos: {e}")

def acrescentar_servidores_ferias():
    try:
        funcoes_aptas = [
            4, 35, 36, 44, 48, 53, 63, 66, 67, 83, 84, 87, 99, 100, 104, 113, 131, 132, 140, 153, 157, 190,
            305, 336, 337, 338, 339, 340, 341, 343, 346, 350, 356, 396, 439, 441, 461, 527, 532, 535, 542, 
            584, 588, 619, 628, 631, 658, 666, 687, 692, 693, 694, 704, 708, 709, 711, 714, 716, 720, 722, 
            729, 730, 747
        ]

        # Faz a consulta de todos os vinculos que não estão na tabela de vinculos ferias coletivas
        vinculos = Vinculo.query\
            .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
            .join(Funcao, Funcao.id == Modulacao.funcao_id)
            
        # Buscando os vínculos que já estão na tabela de vinculos ferias coletivas
        vinculos_nao_desejados = db.session.query(VinculosFeriasColetivas.vinculo_id)

        # Filtrando os vínculos que não estão na tabela de vinculos ferias coletivas
        vinculos = vinculos.filter(
                ~Vinculo.id.in_(vinculos_nao_desejados),
                or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= datetime.now()),
                Funcao.id.in_(funcoes_aptas),
                or_(Modulacao.data_fim.is_(None), Modulacao.data_fim >= datetime.now()),
                Modulacao.data_retirada.is_(None)
            ).all()

        # Print os servidores que serão adicionados
        print(f"Total de servidores a serem adicionados: {len(vinculos)}")

        # for vinculo in vinculos:
        #     print(f"Servidor: {vinculo.servidor.nome} - Cargo: {vinculo.cargo.descricao} - Vínculo ID: {vinculo.id}")

        for vinculo in vinculos:
            vinculo_ferias_coletivas = VinculosFeriasColetivas(
                vinculo_id=vinculo.id,
                status="PENDENTE CRE",
                analise_inicial=False,
                analise_cre=False,
                analise_final=False,
                ano = datetime.now().year,
                gozo_antecipado=False,
                justificativa="ADM"
            )
            db.session.add(vinculo_ferias_coletivas)

        db.session.commit()

    except Exception as e:
        print("Erro ao acrescentar servidores nas férias coletivas:")
        print(e)

def acrescentar_servidores_ferias_lap():
    try:
        # Lista especifica de servidores que não estão presente no arquivo das férias coletivas
        vinculos = [
            27440, 28408, 54855, 30229, 29695, 30844, 25845, 29371, 32312, 20819, 25888, 19230, 31141, 12588
        ]

        for vinculo in vinculos:
            vinculo_ferias_coletivas = VinculosFeriasColetivas(
                vinculo_id=vinculo,
                status="ANALISADO",
                analise_inicial=True,
                analise_cre=False,
                analise_final=True,
                ano = datetime.now().year,
                gozo_antecipado=False,
                justificativa="Servidor está de LAP."
            )
            db.session.add(vinculo_ferias_coletivas)

        db.session.commit()

    except Exception as e:
        print("Erro ao acrescentar servidores nas férias coletivas:")
        print(e)

def excluir_vinculos(ano):
    try:
        # Executa o comando para excluir os registros
        db.session.execute(delete(AnalisesFeriasColetivas).where(AnalisesFeriasColetivas.ferias_id.in_(db.session.query(VinculosFeriasColetivas.id).filter(VinculosFeriasColetivas.ano == ano))))
        db.session.execute(delete(VinculosFeriasColetivas).where(VinculosFeriasColetivas.ano == ano))

        # Altera no banco
        db.session.commit()

        # Mensagem de sucesso
        print("Excluido com sucesso!")

    except Exception as e:
        # Desfaz as alterações no banco
        db.session.rollback()

        # Mostra o erro na tela
        print(str(e))

def excluir_vinculos_inativos(ano):
    try:
        # Faz a consulta de todos os vinculos que não estão na tabela de vinculos ferias coletivas
        vinculos_inativos = db.session.query(Vinculo.id)\
            .join(VinculosFeriasColetivas, VinculosFeriasColetivas.vinculo_id == Vinculo.id)\
            .filter(Vinculo.data_fim <= datetime.now().date())

        # Faz uma consulta trazendo o ferias ID dos vinculos inativos
        ferias_inativos = db.session.query(VinculosFeriasColetivas.id)\
            .filter(VinculosFeriasColetivas.vinculo_id.in_(vinculos_inativos))
        
        # Executa o comando para excluir os registros
        db.session.execute(delete(AnalisesFeriasColetivas).where(AnalisesFeriasColetivas.ferias_id.in_(ferias_inativos)))
        db.session.execute(delete(VinculosFeriasColetivas).where(VinculosFeriasColetivas.ano == ano, VinculosFeriasColetivas.vinculo_id.in_(vinculos_inativos)))

        # Altera no banco
        db.session.commit()

        # Mensagem de sucesso
        print("Excluidos com sucesso!")

    except Exception as e:
        # Desfaz as alterações no banco
        db.session.rollback()

        # Mostra o erro na tela
        print(str(e))

def tirar_servidores_centralizadas(ano):

    # Busca os vinculos da centralizada
    vinculos = db.session.query(VinculosFeriasColetivas.vinculo_id)\
        .join(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
        .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        .filter(
            Unidade.coordenacao_regional_id == 1,
            VinculosFeriasColetivas.ano == ano,
            VinculosFeriasColetivas.status == "PENDENTE CRE",
            Modulacao.data_retirada.is_(None),
            or_(Modulacao.data_fim.is_(None), Modulacao.data_fim >= datetime.now().date())
        )

    # Faz uma consulta trazendo o ferias ID dos vinculos inativos
    ferias_inativos = db.session.query(VinculosFeriasColetivas.id)\
        .filter(VinculosFeriasColetivas.vinculo_id.in_(vinculos))
    
    # Executa o comando para excluir os registros
    db.session.execute(delete(AnalisesFeriasColetivas).where(AnalisesFeriasColetivas.ferias_id.in_(ferias_inativos)))
    db.session.execute(delete(VinculosFeriasColetivas).where(VinculosFeriasColetivas.ano == ano, VinculosFeriasColetivas.vinculo_id.in_(vinculos)))

    # Altera no banco
    db.session.commit()

def tirar_sevidores_pendentes(ano):
    """
    Consulta será usada na última etapa das férias coletivas.
    Foi emitido uma lista com essa mesma consulta para as regionais e após uma análise minusciosa
    foi constatado que esses servidores não possuem direito a férias coletivas.
    """

    # Busca os vinculos que não foram análisados
    consulta = db.session.query(VinculosFeriasColetivas.vinculo_id)\
    .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
    .join(Servidor, Servidor.id == Vinculo.servidor_id)\
    .outerjoin(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    .join(Unidade, Unidade.id == Modulacao.unidade_id)\
    .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
    .filter(VinculosFeriasColetivas.status == "PENDENTE CRE", VinculosFeriasColetivas.ano == ano)\
    .group_by(VinculosFeriasColetivas.vinculo_id)

    # Faz uma consulta trazendo o ferias ID dos vinculos inativos
    ferias_inativos = db.session.query(VinculosFeriasColetivas.id)\
        .filter(VinculosFeriasColetivas.vinculo_id.in_(consulta))

    # Executa o comando para excluir os registros da consulta
    db.session.execute(delete(AnalisesFeriasColetivas).where(AnalisesFeriasColetivas.ferias_id.in_(ferias_inativos)))
    db.session.execute(delete(VinculosFeriasColetivas).where(VinculosFeriasColetivas.vinculo_id.in_(consulta)))

    # Altera no banco
    db.session.commit()

def tirar_contrato_sem_periodo_aquisitivo(ano):
    """
    Foi feito uma consulta anteriormente com os servidores que que possuem função de professor
    e caso o periodo aquisitivo fosse menor que esperado era marcado uma flag com
    gozo sem recebimento
    """
    # Busca todos os registros que não possuem periodo aquisitivo e que seja contrato
    consulta = db.session.query(VinculosFeriasColetivas.vinculo_id)\
    .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
    .filter(VinculosFeriasColetivas.gozo_antecipado == 1, VinculosFeriasColetivas.ano == ano, Vinculo.situacao_vinculo == "Contratado Temporário")

    # Faz uma consulta trazendo o ferias ID dos vinculos buscados na consulta acima
    ferias_inativos = db.session.query(VinculosFeriasColetivas.id)\
        .filter(VinculosFeriasColetivas.vinculo_id.in_(consulta))
    
    # Executa o comando para excluir os registros da consulta
    db.session.execute(delete(AnalisesFeriasColetivas).where(AnalisesFeriasColetivas.ferias_id.in_(ferias_inativos)))
    db.session.execute(delete(VinculosFeriasColetivas).where(VinculosFeriasColetivas.vinculo_id.in_(consulta)))

    # Registra no banco as alterações feitas
    db.session.commit()

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        
        excluir_vinculos(2026)
        inserir_vinculos()
        # acrescentar_servidores_ferias()
        tirar_servidores_centralizadas(2026)

        
       
        


            
