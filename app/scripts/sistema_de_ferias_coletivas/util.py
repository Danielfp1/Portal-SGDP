# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from dateutil.relativedelta import relativedelta
import traceback
import logging
import sys
import os

# Imports de terceiros
from sqlalchemy import or_, and_
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao
from app.models.base.Modulacao import Modulacao
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.CoordenacaoRegional import CoordenacaoRegional

def excluir_vinculos_desativados(ano: int):
    # Busca os vinculos que não estão mais ativos
    vinculos_ferias_inativos = VinculosFeriasColetivas.query\
        .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
        .filter(VinculosFeriasColetivas.ano == ano, Vinculo.data_fim.is_not(None))\
        .all()
    
    logging.info(f"Tem {len(vinculos_ferias_inativos)} vinculos desativados.")
    logging.info(f"Inciando a alteração dos registros.")
    cont = 1

    # Altera os registros definindo como rescindido
    for vinculo in vinculos_ferias_inativos:
        logging.info(f"Alterando {cont}/{len(vinculos_ferias_inativos)} - Vinculo Id: {vinculo.vinculo.id}")
        vinculo.analise_inicial = False
        vinculo.analise_final = False
        vinculo.justificativa = "O vinculo está rescindido ou exonerado."
        vinculo.status = "ANALISADO"
        cont += 1

    db.session.commit()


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

def pre_analise_acrescentados_recentemente(ano):
    
    # Licenças que não interferem nas férias coletivas
    licencas_aprimoramento = [
        "Licença para Aprimoramento Profissional e Participação em Curso de Pós-Graduação - Lei 13.909",
        "Licença para Aprimoramento Profissional - Lei 13.909 - Decisão Judicial",
    ]

    # Funcões que tem direito á férias coletivas
    funcoes_aptas = [
        4, 35, 36, 44, 48, 53, 63, 66, 67, 83, 84, 87, 99, 100, 104, 113, 131, 132, 140, 153, 157, 190,
        305, 336, 337, 338, 339, 340, 341, 343, 346, 350, 356, 396, 439, 441, 461, 527, 532, 535, 542, 
        584, 588, 619, 628, 631, 658, 666, 687, 692, 693, 694, 704, 708, 709, 711, 714, 716, 720, 722, 
        729, 730, 747
    ]
    
    # Funções que tem direito á férias coletivas nas CREs
    funcoes_aptas_cre = [
        172, 173, 181, 357, 556, 659, 738, 739, 747, 
    ]

    # IDs das Coordenacoes regionais 
    cres = [
        23, 26, 34, 35, 36, 112, 145, 162, 169, 174,
        203, 211, 214, 229, 230, 234, 238, 248, 253, 295,
        298, 305, 306, 307, 308, 309, 310, 311, 312, 313,
        314, 315, 316, 317, 318, 319, 467, 712, 1153, 1154
    ]

    # Busca a lista de servidores que estão para ser analisados
    servidores = VinculosFeriasColetivas.query.filter(VinculosFeriasColetivas.status == "AGUARDANDO ANÁLISE INICIAL", VinculosFeriasColetivas.ano == ano).all()
    
    # Número total de registros a serem percorridos
    total = len(servidores)
    
    # inicia o contador
    contador = 0
    
    for servidor in servidores:
        try:
            # Agrega no contador e printa o número do registro
            contador += 1
            print(f"{contador}/{total}")
    
            # Inicia as flags com os valores falsos
            flag_funcao = False
            flag_aquisitivo = False
            flag_funcao_cre = False
            flag_afastamento = False
            ferias_coletivas = True
            flag_gozo_antecipado = False
            justificativa = ""
            servidor.status = "PENDENTE CRE"

            # Busca todas as funcões do servidor
            mdls = Modulacao.query\
            .join(Funcao, Funcao.id == Modulacao.funcao_id)\
            .join(Unidade, Unidade.id == Modulacao.unidade_id)\
            .join(Vinculo, Vinculo.id == Modulacao.vinculo_id)\
            .join(VinculosFeriasColetivas, VinculosFeriasColetivas.vinculo_id == Vinculo.id)\
            .filter(Modulacao.vinculo_id == servidor.vinculo_id,
                    or_(Modulacao.data_fim.is_(None), or_(Modulacao.data_fim >= datetime.now(), Modulacao.data_retirada.is_(None)))
            ).all()

            # Verifica se a função do servidor está apta para tirar férias coletivas
            for mdl in mdls:
                if mdl.funcao.id in funcoes_aptas:
                    flag_funcao = True
                    break
            
            # Data de inicio do cargo
            data_inicio = mdls[0].vinculo.data_inicio

            # Data de fim para o período aquisitivo
            data_fim = datetime(2026, 6, 30)

            # Armazena a diferença entre as duas datas
            diferenca = relativedelta(data_fim, data_inicio)

            # Verifica o tempo de diferença
            if diferenca.years >= 1:
                flag_aquisitivo = True
            else:
                if "Contratado Temp" in mdls[0].vinculo.situacao_vinculo or "Efetivo" in mdls[0].vinculo.situacao_vinculo: 
                    # Caso o servidor tenha um gozo antecipado
                    flag_gozo_antecipado = True

            # Busca a unidade do servidor para ver se está lotado em uma CRE
            for mdl in mdls:
                if mdl.unidade_id in cres:
                    if mdl.funcao.id in funcoes_aptas_cre:
                        flag_funcao_cre = True
                        break
            
            # Busca os afastamentos
            afastamentos = Ocorrencia.query\
                .filter(Ocorrencia.vinculo_id == servidor.vinculo_id,
                    and_(
                        Ocorrencia.data_de_inicio <= datetime(2026, 7, 31),  # começa antes ou em 31/07
                        Ocorrencia.data_de_termino >= datetime(2026, 7, 1)   # termina depois ou em 01/07
                    ),
                    Ocorrencia.data_de_invalidacao.is_(None),
                    Ocorrencia.tipo_de_ocorrencia.notin_(licencas_aprimoramento),
                    Ocorrencia.grupo_de_ocorrencia == "Afastamento"
                )\
                .all()
            
            # Verifica se tem afaastamento
            if len(afastamentos) >= 1:
                flag_afastamento = True

            # Começa a verificar as flags e atualiza o registro no banco
            
            # Verifica se tem função que garante férias
            if not flag_funcao:
                if not flag_funcao_cre:
                    ferias_coletivas = False
                    justificativa += "Servidor não possui função compatível. "

            # Verifica se tem afastamento
            if flag_afastamento:
                ferias_coletivas = False
                justificativa += "Servidor possui afastamento(s) lançado(s). "
            
            # Verifica o periodo aquisitivo            
            if not flag_aquisitivo:
                
                justificativa += "Servidor não adquiriu o período aquisitivo. "
                
                if flag_afastamento:
                    ferias_coletivas = False
                    flag_gozo_antecipado = False
                

            # Se está aprovado ou não
            if ferias_coletivas:
                justificativa += "Servidor foi aprovado na pré análise. "
                
                if flag_gozo_antecipado:
                    servidor.analise_final = True
                    servidor.analise_cre = True
                    servidor.status = "ANALISADO"

            servidor.analise_inicial = ferias_coletivas
            servidor.justificativa = justificativa
            servidor.gozo_antecipado = flag_gozo_antecipado


            db.session.commit()

            print("Proximo Servidor")
    
    
        except Exception as e:
            # Desfaz todos as mudanças no banco
            db.session.rollback()

            # Define uma mensagem de erro no registro
            servidor.justificativa = f"Erro ao rodar servidor. {str(e)}"
            
            # Atualiza o registro no banco
            db.session.commit()

            # Registra no terminal o erro
            print(str(e))

            # Passa para o próximo serivdor
            continue


def acrescentar_servidores_ferias(ano: int):
    """
    Função que acrescenta os vinculos que não se encontram na tabela de férias coletivas
    """

    try:
        # Cargos que tem direito a férias coletivas
        cargos = [1,1838,1906,2,2175,2194,2304,2329,2403,2406,2416,2433,2548,2580,2611,2684,2690,2692,2753,2770,2804,2959,3,3018,3163,3165,3168,3289,3290,3420,3438,3448,3581,3584,4,458,491,5,516,6,7,8,898,967,968,515,3879,3736]

         # Faz a consulta com os vinculos que tem direito a férias coletivas
        vinculos = Vinculo.query\
            .join(Cargo, Cargo.id == Vinculo.cargo_id)\
            .filter(Cargo.id.in_(cargos), or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= datetime.now()))
        
        # Buscando os vínculos que já estão na tabela de vinculos ferias coletivas
        vinculos_nao_desejados = db.session.query(VinculosFeriasColetivas.vinculo_id).filter(VinculosFeriasColetivas.ano == ano)

        # Filtrando os vínculos que não estão na tabela de vinculos ferias coletivas
        vinculos = vinculos.filter(~Vinculo.id.in_(vinculos_nao_desejados)).all()

        # Print os servidores que serão adicionados
        print(f"Total de servidores a serem adicionados: {len(vinculos)}")

        for vinculo in vinculos:
            vinculo_ferias_coletivas = VinculosFeriasColetivas(
                vinculo_id=vinculo.id,
                status="AGUARDANDO ANÁLISE INICIAL",
                analise_inicial=False,
                analise_cre=False,
                analise_final=False,
                ano = ano,
                gozo_antecipado=False,
                justificativa=""
            )
            db.session.add(vinculo_ferias_coletivas)

        db.session.commit()
    
    except Exception as e:
        logging.error("Não foi possivel incluir servidores - {e}")
        db.session.rollback()

def servidores_lap(ano):
    """
    Verifica quais são os servidores de LAP (licença Aprimoramento) e concede férias coletivas
    """
    # Inicia o contador
    cont = 0

    # Licenças que não interferem nas férias coletivas
    licencas_aprimoramento = [
        "Licença para Aprimoramento Profissional e Participação em Curso de Pós-Graduação - Lei 13.909",
        "Licença para Aprimoramento Profissional - Lei 13.909 - Decisão Judicial",
    ]

    # Busca os vinculos que estão de LAP
    vinculos = VinculosFeriasColetivas.query\
        .join(Ocorrencia, Ocorrencia.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
        .filter(
            VinculosFeriasColetivas.ano == ano,
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.in_(licencas_aprimoramento),
            Ocorrencia.grupo_de_ocorrencia == "Afastamento",
            Ocorrencia.data_de_termino >= datetime(ano, 6, 30)
        ).all()

    for vinculo in vinculos:
        cont += 1
        print(f"{cont}/{len(vinculos)}")
        vinculo.analise_final = True
        vinculo.justificativa = "Servidor está de LAP."
        vinculo.analise_cre = True
        vinculo.analise_inicial = True
        vinculo.status = "ANALISADO"
        print("Próximo servidor")
    
    db.session.commit()

    print("Finalizou")

def buscar_afastamentos_vinculos_analisados(ano):
    """
    Retorna os servidores que já foram analisados e possuem afastamentos para serem analisados novamente
    """
    # Licenças que não devem ser consideradas
    licencas_aprimoramento = [
        "Licença para Aprimoramento Profissional e Participação em Curso de Pós-Graduação - Lei 13.909",
        "Licença para Aprimoramento Profissional - Lei 13.909 - Decisão Judicial",
    ]

    # Servidores que já foram análisados e concedidos férias coletivas
    servidores_analisados = VinculosFeriasColetivas.query\
        .with_entities(VinculosFeriasColetivas.vinculo_id)\
        .filter(VinculosFeriasColetivas.ano == ano, VinculosFeriasColetivas.status == 'ANALISADO', VinculosFeriasColetivas.analise_final == True)
    
    # Consulta de servidores análisados que possuem afastamentos durante as férias coletivas
    ocorrencias = Ocorrencia.query\
        .filter(
            Ocorrencia.vinculo_id.in_(servidores_analisados),
            and_(Ocorrencia.data_de_inicio <= datetime(ano, 7, 31), Ocorrencia.data_de_termino >= datetime(ano, 6, 30)),
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.not_in(licencas_aprimoramento),
            Ocorrencia.grupo_de_ocorrencia == "Afastamento"
        ).all()
    
    # Verifica se tem servidores
    if ocorrencias:
        logging.info("Alterando o status dos servidores")
        
        for vinculo in ocorrencias:
            # Busca o registro e altera o status para ser análisado novamente
            analiseVinculo = VinculosFeriasColetivas.query.filter(
                VinculosFeriasColetivas.vinculo_id == vinculo.vinculo_id,
                VinculosFeriasColetivas.ano == ano
            ).first()

            analiseVinculo.status = "ANALISADO"
            analiseVinculo.analise_inicial = 0
            analiseVinculo.analise_cre = 0
            analiseVinculo.analise_final = 0
            analiseVinculo.justificativa = "Servidor possui afastamento(s) lançado(s). Definido como carta de férias pelo script pós prazo de análise"

        db.session.commit()

    logging.info("Finalizado")

def retirar_servidores_regionais(ano):
    """
    Retira os servidores que trabalham na regional
    """
    # Busca os vinculos a serem excluidos
    vinculos = VinculosFeriasColetivas.query\
        .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
        .join(Unidade, Unidade.id == Vinculo.unidade_id)\
        .filter(Unidade.nome_analitico.ilike("COORDENAÇÃO REGIONAL DE EDUCAÇÃO%"), VinculosFeriasColetivas.ano == ano).all()

    logging.info(f"Foram encontrados {len(vinculos)} a serem excluidos")
    # Percorre e exclui
    for vinculo in vinculos:
        analises = AnalisesFeriasColetivas.query.filter(AnalisesFeriasColetivas.ferias_id == vinculo.id).all()

        if analises:
            for analise in analises:
                db.session.delete(analise)
                
        db.session.delete(vinculo)

    db.session.commit()

    logging.info("Registros excluidos com sucesso")
if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        # excluir_vinculos_desativados(2026)
        # acrescentar_servidores_ferias(2026)
        # pre_analise_acrescentados_recentemente(2026)
        # servidores_lap(2026)
        buscar_afastamentos_vinculos_analisados(2026)
        # retirar_servidores_regionais(2026)