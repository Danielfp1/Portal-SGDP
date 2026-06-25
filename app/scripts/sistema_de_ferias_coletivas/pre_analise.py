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
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Municipio import Municipio
from app.models.base.Servidor import Servidor
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao

def pre_analise(ano):
    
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
    servidores = VinculosFeriasColetivas.query.filter(VinculosFeriasColetivas.justificativa.is_(None), VinculosFeriasColetivas.ano == ano).all()
    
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

    # # Busca os vinculos que estão de LAP
    # vinculos = VinculosFeriasColetivas.query\
    #     .join(Ocorrencia, Ocorrencia.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    #     .filter(Ocorrencia.data_de_invalidacao.is_(None),
    #         Ocorrencia.tipo_de_ocorrencia.in_(licencas_aprimoramento),
    #         Ocorrencia.grupo_de_ocorrencia == "Afastamento",
    #         Ocorrencia.data_de_termino >= datetime(2025, 6, 30)   # termina depois ou em 01/07
    #     ).all()
    
    # vinculos = db.session.query(VinculosFeriasColetivas.vinculo_id).filter(VinculosFeriasColetivas.ano == ano)\
    
    ocorrencias = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .join(Servidor, Servidor.id == Vinculo.servidor_id)\
        .with_entities(Ocorrencia.tipo_de_ocorrencia, Ocorrencia.vinculo_id, Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino, Servidor.cpf, Vinculo.vinculo)\
        .filter(
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.in_(licencas_aprimoramento),
            Ocorrencia.grupo_de_ocorrencia == "Afastamento",
            and_(Ocorrencia.data_de_termino >= datetime(2026, 6, 30),Ocorrencia.data_de_inicio <= datetime(2026, 7, 31))
        ).all()

    total = len(ocorrencias)
    print(total)

    # for vinculo in vinculos:
    #     cont += 1
    #     print(f"{cont}/{total}")
    #     vinculo.analise_final = True
    #     vinculo.justificativa = "Servidor está de LAP."
    #     vinculo.analise_cre = True
    #     vinculo.analise_inicial = True
    #     vinculo.status = "ANALISADO"

    #     db.session.commit()
    #     print("Próximo servidor")

    # Convertendo para DataFrame
    df = pd.DataFrame(ocorrencias, columns=["Ocorrência", "vinculo_id", "Data Inicio", "Data fim", "CPF", "Vinculo"])

    # Exportando para Excel
    caminho_arquivo = r"C:\Users\06343161171\Desktop\ferias_coletivas_andamento_2026.xlsx"
    df.to_excel(caminho_arquivo, index=False)

    print("Finalizou")

def servidores_aposentados(ano):
    """
    Função utilizada para marcar quais servidores estão aposentados e estão pra análise das férias coletivas
    """
    
    # Query de busca dos servidores aposentados com base no ano informado
    query = f"""
        SELECT 
            sv.vinculo
        FROM SGDP_SISTEMA_FERIAS_COLETIVAS_VINCULOS_FERIAS_COLETIVAS ferias
        JOIN
            SGDP_VINCULOS sv
                ON
            sv.id = ferias.vinculo_id
        JOIN
            ocorrencias_servidor os
                ON
            os.codigo_vinculo = sv.vinculo
        WHERE
            ferias.ano = {ano}
                AND
            os.dc_ocorrencia IN ('Aposentadoria Voluntária', 'Aposentadoria por Invalidez', 'Aposentadoria Compulsório', 'Aposentadoria Judicial', 'Aposentadoria')
                AND
            os.dt_final IS NULL
    """
    # Consulta no banco
    ocorrencias = pd.read_sql(query, db.engine)

    # Verifica se possui registros
    if ocorrencias.empty:
        logging.info("Não tem servidores aposentados para análise.")
        return
    
    # Perocorre os registros alterando os status na tabela de analise
    for i, row in ocorrencias.iterrows():
        
        analise_ferias = (
            VinculosFeriasColetivas.query
            .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)
            .filter(
                Vinculo.vinculo == str(row['vinculo']),
                VinculosFeriasColetivas.ano == ano
            )
            .first()
        )
        
        if analise_ferias:
            analise_ferias.analise_inicial = 0
            analise_ferias.analise_final = 0
            analise_ferias.justificativa = "Servidor está aposentado."
            analise_ferias.status = "ANALISADO"

    db.session.commit()
    logging.info("ACABOOOOU")
    
    
if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        
        # pre_analise(2026)
        servidores_aposentados(2026)
        # servidores_lap(2026)

