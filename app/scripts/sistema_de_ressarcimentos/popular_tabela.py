import os
import re
import pandas as pd
import sys

from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import create_engine, func, cast, Date
from sqlalchemy.exc import SQLAlchemyError

from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Referencia import Referencia
from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
from app.models.sistema_de_ressarcimentos.Ressarcimento import Ressarcimento
from app.models.sistema_de_ressarcimentos.RessarcimentoValores import RessarcimentoValores
from app.models.sistema_de_ressarcimentos.VinculosExternos import VinculosExternos

# Adiciona a coluna de processo valores da tabela PERIODO.xlsx na tabela DadosCessao do banco de dados.
# def normalizar_processo(valor):
#     if pd.isna(valor):
#         return "não encontrado"

#     valor = str(valor).strip()

#     # Remove .0 quando o Excel transforma número inteiro em float
#     if valor.endswith(".0"):
#         valor = valor[:-2]

#     return valor

# def cadastrar_cessao(data_inicio, data_fim, vinculo, dados_vinculo, dados_cessao):
#     """
#     Verifica se a cessão já existe.
#     Caso não exista, cadastra uma nova cessão.
#     Também registra o processo de ressarcimento vindo do PERIODO.xlsx.
#     """
#     try:

#         # ==========================================
#         # PROCESSO DE RESSARCIMENTO
#         # ==========================================

#         if pd.isna(dados_cessao["processo_valores"]):
#             processo_ressarcimento = "não encontrado"
#         else:
#             processo_ressarcimento = normalizar_processo(
#                 dados_cessao["processo_valores"]
#             )

#         # ==========================================
#         # VERIFICA SE A CESSÃO JÁ EXISTE
#         # ==========================================

#         cessao = (
#             CessaoVinculos.query
#             .join(
#                 Vinculo,
#                 Vinculo.id == CessaoVinculos.vinculo_id
#             )
#             .join(
#                 DadosCessao,
#                 DadosCessao.id == CessaoVinculos.processo_id
#             )
#             .filter(
#                 Vinculo.vinculo == vinculo,
#                 cast(DadosCessao.data_inicio_cessao, Date) == data_inicio,
#                 cast(DadosCessao.data_fim_cessao, Date) == data_fim
#             )
#             .first()
#         )

#         # ==========================================
#         # SE JÁ EXISTE, ATUALIZA O PROCESSO
#         # ==========================================

#         if cessao:

#             dados_cessao_banco = DadosCessao.query.get(
#                 cessao.processo_id
#             )

#             if dados_cessao_banco:
#                 dados_cessao_banco.processo_ressarcimento = (
#                     processo_ressarcimento
#                 )

#                 db.session.commit()

#             return cessao.processo_id

#         # ==========================================
#         # IDENTIFICA O TIPO DA CESSÃO
#         # ==========================================

#         dado_tipo_cessao = str(
#             dados_vinculo["Orgao_Origem"]
#         )

#         if "SECRETARIA DE ESTADO DA EDUCAÇÃO - SEDUC" in dado_tipo_cessao:
#             tipo_cessao = "Saída"
#         else:
#             tipo_cessao = "Entrada"

#         # ==========================================
#         # CRIA NOVA CESSÃO
#         # ==========================================

#         nova_cessao = DadosCessao(
#             origem=dados_vinculo["Orgao_Origem"],
#             cessionario=dados_cessao["Cessionario"],
#             onus=dados_cessao["dossie"],

#             ato_numero=(
#                 "0"
#                 if pd.isna(dados_cessao["portaria_numero"])
#                 else str(
#                     dados_cessao["portaria_numero"]
#                 ).strip()
#             ),

#             ato_data=dados_cessao["portaria_data"],
#             ato=dados_cessao["tipo_ato"],

#             numero_diario_oficial="0",
#             data_diario_oficial=date.today(),

#             observacao_diario_oficial=(
#                 "Numero Diario oficial não encontrado"
#                 if pd.isna(dados_cessao["Diario_Oficial"])
#                 else str(
#                     dados_cessao["Diario_Oficial"]
#                 ).strip()
#             ),

#             data_inicio_cessao=dados_cessao["Inicio_Cessao"],
#             data_fim_cessao=dados_cessao["Termino_Cessao"],

#             processo_cessao=(
#                 "não encontrado"
#                 if pd.isna(dados_cessao["processo"])
#                 else str(
#                     dados_cessao["processo"]
#                 ).strip()
#             ),

#             # ==========================================
#             # PROCESSO DE RESSARCIMENTO
#             # VEM DO PERIODO.PROCESSO_VALORES
#             # ==========================================

#             processo_ressarcimento=processo_ressarcimento,

#             tipo_cessao=tipo_cessao,

#             cargo_cadastro=dados_vinculo["Cargo"],

#             lotacao_cadastro=(
#                 "Lotação não encontrada"
#                 if pd.isna(dados_vinculo["Lotacao"])
#                 else str(
#                     dados_vinculo["Lotacao"]
#                 ).strip()
#             ),
#         )

#         # ==========================================
#         # SALVA
#         # ==========================================

#         db.session.add(nova_cessao)
#         db.session.commit()

#         return nova_cessao.id

#     except Exception as e:
#         db.session.rollback()
#         print(f"Erro ao criar Dados Cessao: {e}")
#         return None

def cadastrar_cessao(data_inicio, data_fim, vinculo, dados_vinculo, dados_cessao):
    """
    Função que verifica se ja existe
    Cessão e caso necessario cadastra
    """
    try:
        
        # VERIFICA SE A CESSÃO JÁ ESTÁ CADASTRADA NO BANCO
        cessao = CessaoVinculos.query\
            .join(Vinculo, Vinculo.id == CessaoVinculos.vinculo_id)\
            .join(DadosCessao, DadosCessao.id == CessaoVinculos.processo_id)\
            .filter(
                Vinculo.vinculo == vinculo, 
                cast(DadosCessao.data_inicio_cessao, Date) == data_inicio,
                cast(DadosCessao.data_fim_cessao, Date) == data_fim).first()
            
        if cessao:
            return cessao.processo_id
        
        # IDENTIFICA O TIPO DA CESSÃO COM BASE NO ÓRGÃO DE ORIGEM
        dado_tipo_cessao = str(dados_vinculo["Orgao_Origem"])
        
        if "SECRETARIA DE ESTADO DA EDUCAÇÃO - SEDUC" in dado_tipo_cessao:
            tipo_cessao = "Saída"
        else:
            tipo_cessao = "Entrada"
        
        # CASO A CESSÃO NÃO EXISTA, REALIZA O CADASTRO
        nova_cessao = DadosCessao(
            origem = dados_vinculo["Orgao_Origem"],
            cessionario = dados_cessao["Cessionario"], 
            onus = dados_cessao["dossie"], 
            ato_numero=(
                "0"
                if pd.isna(dados_cessao["portaria_numero"])
                else str(dados_cessao["portaria_numero"]).strip()
            ), 
            ato_data = dados_cessao["portaria_data"], 
            ato = dados_cessao["tipo_ato"], 
            numero_diario_oficial = "0",
            data_diario_oficial = date.today(), 
            observacao_diario_oficial =("Numero Diario oficial não encontrado"
                                        if pd.isna( dados_cessao["Diario_Oficial"])
                                        else str(dados_cessao["Diario_Oficial"])
                                        ), 
            data_inicio_cessao = dados_cessao["Inicio_Cessao"], 
            data_fim_cessao = dados_cessao["Termino_Cessao"], 
            processo_cessao = ("não encontrado"
                                if pd.isna(dados_cessao["processo"])
                                else str(dados_cessao["processo"])
                                ),  
            tipo_cessao = tipo_cessao, 
            cargo_cadastro = dados_vinculo["Cargo"], 
            lotacao_cadastro=(
                "Lotação não encontrada"
                if pd.isna(dados_vinculo["Lotacao"])
                else str(dados_vinculo["Lotacao"]).strip()
            ),
            processo_ressarcimento=(
                "não encontrado"
                if pd.isna(dados_cessao["processo_valores"])
                else str(dados_cessao["processo_valores"]).strip()
            ),  
        )
            
        # ADICIONA A NOVA CESSAO A CESSAO E GERA O ID
        db.session.add(nova_cessao)
        db.session.commit()
             
        return nova_cessao.id
    except Exception as e: 
        db.session.rollback()
        print(f"Erro ao criar Dados Cessao: {e}")
        return None
    
def registrar_vinculos(id_cessao, vinculo, dados_vinculo):
    
    try:
        # VERIFICA SE TEM REGISTRO EM CESSAOVINCULOS
        cessao_vinculo = CessaoVinculos.query.filter(CessaoVinculos.processo_id == id_cessao).first()
        
        if not cessao_vinculo:
            # BUSCA O VINCULO INTERNO
            vinculo_interno = Vinculo.query.filter(Vinculo.vinculo == vinculo).first()
            
            vinculo_externo = None
            
            # IDENTIFICA O VINCULO EXTERNO APARTIR DO ORGÃO DE ORIGEM
            if not "SECRETARIA DE ESTADO DA EDUCAÇÃO - SEDUC" in str(dados_vinculo["Orgao_Origem"]):
                
                # VERIFICA SE TEM VINCULO EXTERNO
                vinculo_externo = VinculosExternos.query.filter(VinculosExternos.cpf == dados_vinculo["Cpf"]).first()
                
                # CRIA NOVO REGISTRO EXTERNO
                if not vinculo_externo:
                    vinculo_externo = VinculosExternos(
                        vinculo=dados_vinculo["Vinculo"],
                        nome=dados_vinculo["Nome_Servidor"],
                        cpf=dados_vinculo["Cpf"],
                        cargo=dados_vinculo["Cargo"],
                        lotacao=dados_vinculo["Lotacao"]
                    )

                    db.session.add(vinculo_externo)
                    db.session.commit()

            # CRIA NOVO REGISTRO EM CESSAO_VINCULO
            cessao_vinculo = CessaoVinculos(
                processo_id=id_cessao,
                vinculo_id=vinculo_interno.id if vinculo_interno else None,
                vinculo_externo_id=vinculo_externo.id if vinculo_externo else None
                
            )

            db.session.add(cessao_vinculo)
            db.session.commit()
        
        return cessao_vinculo.id
    except Exception as e: 
        db.session.rollback()
        print(f"Erro ao criar Cessao Vinculo: {e}")
        return None
    
def registrar_ressarcimentos_periodo(id_cessao, dados_valores: pd.DataFrame, periodos: dict):
    
    try:

        for _, row in dados_valores.iterrows():
            
            # CONSULTA BUSCANDO O RESSARCIMENTO
            ressarcimento = Ressarcimento.query.filter(Ressarcimento.cessao_id == id_cessao,
                                    Ressarcimento.referencia_id == periodos[f"{row['REFERENCIA']}"]).first()

            # SE NÃO TEM RESSARCIMENTO, CRIA UM REGISTRO
            if not ressarcimento:
                novo_ressarcimento = Ressarcimento(
                    cessao_id = id_cessao,
                    referencia_id = periodos[f"{row['REFERENCIA']}"],
                    observacao = row["OBS"] + " - Importado do sistema Access",
                    status = "RESSARCIDO" if row["DATA_PAGAMENTO"] != "nan" else "PENDENTE",
                    data_pagamento = row["DATA_PAGAMENTO"] if row["DATA_PAGAMENTO"] != "nan" else None
                )
                
                db.session.add(novo_ressarcimento)
                db.session.commit()
                
                ressarcimento = novo_ressarcimento
            
            # VERIFICA SE TEM VALOR NA TABELA 
            RessarcimentoValores.query.filter(RessarcimentoValores.ressarcimento_id == ressarcimento.id).delete(synchronize_session=False)
            db.session.commit()
            
            # CRIA VALOR NA TABELA
            dados_valores_ressarcimento = [RessarcimentoValores(ressarcimento_id=ressarcimento.id,
                                                                tipo="BRUTO",
                                                                valor=row["BRUTO2"]),
                                           RessarcimentoValores(ressarcimento_id=ressarcimento.id,
                                                                tipo="FERIAS",
                                                                valor=row["FERIAS_PARCELADA"]),
                                           RessarcimentoValores(ressarcimento_id=ressarcimento.id,
                                                                tipo="DECIMO_TERCEIRO",
                                                                valor=row["13_PARCELADA"]),
                                           RessarcimentoValores(ressarcimento_id=ressarcimento.id,
                                                                tipo="PATRONAL",
                                                                valor=row["PATRONAL"]),
                                           RessarcimentoValores(ressarcimento_id=ressarcimento.id,
                                                                tipo="TOTAL",
                                                                valor=row["TOTAL"] + (row["PATRONAL"]/12))
                                           ]
            db.session.add_all(dados_valores_ressarcimento)
            db.session.commit()
            
        return ressarcimento.id
    except Exception as e: 
        db.session.rollback()
        print(f"Erro ao criar registro de valores em RessarcimentoValores: {e}")
        return None

app = create_context()
with app.app_context():

    # CAMINHOS DOS ARQUIVOS EXCEL
    excel_periodo = r"C:\Users\70382902157\Documents\PERIODO.xlsx"
    excel_valores = r"C:\Users\70382902157\Documents\VALORES.xlsx"
    excel_dados = r"C:\Users\70382902157\Documents\Dados.xlsx"

    # LER OS EXCEL
    df_periodo = pd.read_excel(excel_periodo)
    df_valores = pd.read_excel(excel_valores)
    df_dados = pd.read_excel(excel_dados)
    
    # NORMALIZA A COULUNA COMO STR E RETIRA CARACTERES RESERVADOS
    df_periodo["Vinculo"] = df_periodo["Vinculo"].astype(str).str.strip()
    df_valores["OBS"] = df_valores["OBS"].astype(str).str.strip()
    df_valores["DATA_PAGAMENTO"] = df_valores["DATA_PAGAMENTO"].astype(str).str.strip()
    df_dados["Vinculo"] = df_dados["Vinculo"].astype(str).str.strip()
      
    # BUSCA OS VINCULOS DAQUELE CPF    
    vinculos = df_periodo["Vinculo"].dropna().unique().tolist()

    for vinculo in vinculos:
        
        # vinculo = "124721"
        
        # BUSCANDO OS PERIODOS DE UM VINCULO         
        df_periodos_vinculo = df_periodo[df_periodo["Vinculo"]== vinculo]
        
        # BUSCA DADOS DO VINCULO
        df_dados_vinculo = df_dados[df_dados["Vinculo"] == vinculo]
        
        # PERCORRE CADA PERÍODO DE CESSÃO DO VÍNCULO
        for index, row in df_periodos_vinculo.iterrows():
            
            data_inicio = pd.to_datetime(row["Inicio_Cessao"]).date()
            data_fim = pd.to_datetime(row["Termino_Cessao"]).date()
            
            id_cessao = cadastrar_cessao(data_inicio, data_fim, vinculo, df_dados_vinculo.iloc[0], row)
            
            if not id_cessao:
                print(f"{df_dados_vinculo["Nome_Servidor"]} - {vinculo} : Cessão não cadastrada")
                continue
            
            # ID DOS VINCULOS DA CESSAO - CRIA OS REGISTROS DE VINCULOS EXTERNOS SE NÃO TIVER 
            id_cessao_vinculos = registrar_vinculos(id_cessao, vinculo,  df_dados_vinculo.iloc[0])
            
            if not id_cessao_vinculos:
                print(f"{df_dados_vinculo["Nome_Servidor"]} - {vinculo} : Registros dos vinculos nao criado")
                continue
            
            # CONSULTA E FILTRA PELO MES E ANO DO PERIODO
            periodos = Referencia.query.filter(Referencia.mes >= data_inicio.month, Referencia.mes <= data_fim.month, Referencia.ano == data_inicio.year).all()
            
            # TRANSFORMA PERIODO EM STRING E PERCORRE PERIODO
            periodos_filtro = [int(f"{str(periodo.mes)+str(periodo.ano)}") for periodo in periodos]
            
            # JUNTA AS STRING EX:62026 E PEGA O ID DO PERIODO
            referencias = {f"{str(periodo.mes)+str(periodo.ano)}": periodo.id for periodo in periodos}
            
            # COMPARA O VINCULO DO BANCO E DA TABELA VALORES E SE A REFERENCIA E periodos_filtro SÃO OS MESMOS
            df_ressarcimentos_vinculo = df_valores[(df_valores["IDEN VÍNCULO"] == vinculo) &(df_valores["REFERENCIA"].isin(periodos_filtro))]
            
            if df_ressarcimentos_vinculo.empty:
                print(
                    f"{df_dados_vinculo.iloc[0]['Nome_Servidor']} - "
                    f"vínculo {vinculo}: "
                    f"não existem valores para o período "
                    f"{data_inicio.strftime('%m/%Y')}."
                )
                continue
            
            registrar_ressarcimentos_periodo(id_cessao, df_ressarcimentos_vinculo, referencias)
            
            print(f"{data_inicio} - {data_fim} do vinculo{vinculo}: concluido")
            
                