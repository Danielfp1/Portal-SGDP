import sys
import os
import pandas as pd
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from requests import RequestException, Timeout
from itertools import islice
from sqlalchemy import create_engine
from dotenv import load_dotenv


sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.requests import requests_session
from app.config.config import create_context
from app.config.db import db

string_de_conexao = os.getenv('DATABASE_URI')
engine = create_engine(string_de_conexao)


df = pd.read_sql_query(
    """
    SELECT 
        ss.cpf, 
        sv.*, 
        sc.descricao AS cargo
    FROM SGDP_VINCULOS sv
        JOIN SGDP_CARGOS sc 
            ON sv.cargo_id = sc.id 
        JOIN SGDP_SERVIDORES ss 
            ON ss.id = sv.servidor_id 
    WHERE sc.id IN (
            373, 374, 2380, 3106, 3251, 3296, 3677
        )
        AND (sv.data_fim IS NULL OR sv.data_fim > '2025-09-23')
        AND (sv.data_inicio < '2015-07-28')

    UNION ALL

    SELECT 
        ss.cpf, 
        sv.*, 
        sc.descricao AS cargo
    FROM SGDP_VINCULOS sv
        JOIN SGDP_CARGOS sc 
            ON sv.cargo_id = sc.id 
        JOIN SGDP_SERVIDORES ss 
            ON ss.id = sv.servidor_id 
    WHERE sc.id IN (1, 2, 3, 4)
        AND (sv.data_fim IS NULL OR sv.data_fim > '2025-09-23')
        AND (sv.data_inicio < '2015-04-28')
    """,
    engine
)


def calcular_status(licencas):
    status = "" 
    licencas_limite={
        "LIP" : 30,
        "LMB" : 60,
        "LMA" : 90,
        "MAND" : 0, # Placeholder
        "DISP" : 0, # Placeholder
        "VERIFICAR": 30 # Placeholder
    }

    total = sum(licencas.values())

    if total == 0:
        status = "ADQUIRIDO" 
    else:
        for chave in licencas_limite:
            limite = licencas_limite.get(chave,0)
            atual = licencas.get(chave,0)

            # Se algum valor for maior que o limite → INTERROMPIDO
            if atual > limite:
                return "INTERROMPIDO"

            # Se algum valor for menor que o limite → SUSPENSO - ADQUIRIDO
            if atual <= limite:
                status = "SUSPENSO - ADQUIRIDO"
    return status


def batched(iterable, n):
    it = iter(iterable)
    while True:
        chunk = list(islice(it, n))
        if not chunk:
            break
        yield chunk

def calcular_quinquenios(df,usuario_id):
    try:

        #Percorre o dataframe
        for index,row in df.iterrows(): #df_filtrado
            if "Professor" in row['cargo']:
                data_marco = date(2020, 4, 28)
            else:
                data_marco = date(2020,7,30)
            inicio = row['data_inicio']
            vinculo_id = row['id']
            
            lista_quinquenios=[]
            resultado = pd.DataFrame(columns=['vinculo_id','ordem_quinquenio','inicio','fim','status_q','justificativa'])
            justificativa = ''
            ordem = 0
            fim = inicio + relativedelta(years=5) - relativedelta(days=1)
            status= ""

            status_ultimo = None
            while pd.Timestamp(fim) < pd.Timestamp(data_marco):
                inicio_str = inicio.strftime("%Y-%m-%d")
                fim_str = fim.strftime("%Y-%m-%d")
                
                
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo", json={
                    'vinculo_id': vinculo_id,
                    'inicio': inicio_str,
                    'fim': fim_str
                })

                resposta = response.json()

                #Verificação da resposta
                if not resposta['status']=='success':
                    print("Não foi!", resposta['traceback'])

                licencas={
                    "LIP" : 0,
                    "LMB" : 0,
                    "LMA" : 0,
                    "MAND" : 0,
                    "DISP" : 0,
                    "VERIFICAR" :0
                }
                
                if len(resposta['data']) > 0:
                    afast_cont=0
                    for afastamento in resposta['data']:
                        afast_cont+=1
                        #print(afastamento)

                        #Converte em tipo date
                        inicio_afast = datetime.strptime(afastamento['data_de_inicio'],"%Y-%m-%d").date()
                        fim_afast  = datetime.strptime(afastamento['data_de_termino'],"%Y-%m-%d").date()
                        
                        tipo_afastamento = afastamento['tipo_afastamento']
                        dias = (fim_afast + relativedelta(days=1) - inicio_afast).days
                        
                        #Caso o tipo do afastamento não interferir na contagem de dias
                        if tipo_afastamento in licencas:
                            licencas[tipo_afastamento] += dias
                            
                        status = calcular_status(licencas)

                        if status == "INTERROMPIDO":
                            fim = fim_afast
                            justificativa = afastamento['tipo_afastamento']
                            total_dias = sum(licencas.values())
                            break
                        else:
                            total_dias = sum(licencas.values())
                            fim = fim + relativedelta(days=total_dias)

                    #print(ordem,"º quinquenio")
                    #print(afast_cont," afastamento(s)")
                    #print(total_dias," dia(s)\n")
                else: # Se vetor estiver vazio, não existe afastamento e a data fim não será alterada.
                    status = "ADQUIRIDO"

                #Se não for o primeiro quinquenio, verificar o status do último: se for diferente de "INTERROMPIDO", somar no contador
                if not status_ultimo or status_ultimo != "INTERROMPIDO":
                    ordem+=1

                inicio_str = inicio.strftime("%Y-%m-%d")
                fim_str = fim.strftime("%Y-%m-%d")

                status_ultimo = status
                nova_linha = {
                    'ordem_quinquenio': ordem,
                    'inicio': inicio_str,
                    'fim': fim_str,
                    'status_q': status,
                    'justificativa': justificativa,
                    'usufruida': False
                }
                resultado = pd.concat([resultado, pd.DataFrame([nova_linha])], ignore_index=True)
                inicio = fim + relativedelta(days=1)
                fim += relativedelta(years=5) 

                lista_quinquenios.append(nova_linha)

            #Monta string da descrição
            partes_descricao = [
                f"{q['ordem_quinquenio']}º | {(q['status_q'] or '').strip()} | {(q.get('justificativa') or '').strip()}"
                for q in lista_quinquenios
            ]
            descricao = "\n".join(p for p in partes_descricao if p)

            yield {
                    'usuario_id':usuario_id,
                    'vinculo_id_calculado': vinculo_id,
                    'descricao':descricao,
                    'quinquenios':lista_quinquenios,
            }

    except (RequestException, Timeout,Exception) as e:
        # trate como preferir (retry, log, abortar, etc.)
        print(f"Erro ao conectar a API: {e}")


def enviar_em_lotes(df, usuario_id, batch_size, requests_session):

    for lote in batched(calcular_quinquenios(df, usuario_id), batch_size):
        lote = list(lote)

        payload = { 
            "usuario_id": usuario_id,
            "data": lote   # lista de servidores
        }

        try:
            resp = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_quinquenios",
                json=payload,
                timeout=120
            )
            resp.raise_for_status()
            print(resp.json())
        except (RequestException, Timeout,Exception) as e:
            print(f"Falha ao enviar lote com {len(lote)} servidores: {e}")


    

if __name__ == "__main__":
#     # Cria um contexto do Flask para accessar o banco de dados"
#     app = create_context()
#     with app.app_context():


    vinculo = 239494 #243838 #23082
    lista_vinculos = [254592,239494,243838]
    
    #Filtra o dataframe
    df=df[df['vinculo'].isin(lista_vinculos)]
    #df=df[df['vinculo'] == vinculo]

    usuario_id = 124  #UserID placeholder

    #Envia pacotes de 10 em 10
    enviar_em_lotes(df, usuario_id, 10, requests_session)



