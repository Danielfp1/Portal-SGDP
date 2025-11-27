import sys
import os
import time
import math
import pandas as pd
from itertools import batched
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
        AND (sv.data_fim IS NULL OR sv.data_fim > GETDATE())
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
        AND (sv.data_fim IS NULL OR sv.data_fim > GETDATE())
        AND (sv.data_inicio < '2015-04-28')
    """,
    engine
)


def calcular_status(licencas):
    status = "" 
    licencas_limite={
        "LIP" : 30,
        "LAC" : 30,
        "LMB" : 60,
        "LMA" : 90,
        "MAND" : 0,
        "DISP" : 30, 
        "VERIFICAR": 30 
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

def checar_lp_meses(lista_vinculos_id: list[int]) -> int:
    """
    Retorna a quantidade TOTAL de meses completos
    considerando meses reais (não dias fixos).
    """

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
        json={"vinculos_id": lista_vinculos_id}
    )

    itens = response.json()

    # Garante ordenação cronológica
    itens = sorted(itens, key=lambda x: x["data_de_inicio"])

    total_meses = 0
    marco_atual = None

    for item in itens:

        inicio = item["data_de_inicio"]
        if isinstance(inicio, str):
            inicio = datetime.strptime(inicio, "%Y-%m-%d").date()

        fim = item["data_de_termino"]
        if isinstance(fim, str):
            fim = datetime.strptime(fim, "%Y-%m-%d").date()

        if marco_atual is None:
            marco_atual = inicio

        # Se houver um "buraco" entre os períodos, reinicia a contagem dali
        if inicio > marco_atual:
            marco_atual = inicio

        # Conta mês por mês
        while True:
            proximo_mes = marco_atual + relativedelta(months=1)

            if proximo_mes <= fim:
                total_meses += 1
                marco_atual = proximo_mes
            else:
                break

    return total_meses

def calcular_quinquenios(df,usuario_id):
    try:
        tipo_cargo = None
        tempo_de_cargo = None
        inicio_de_cargo = None
        #Percorre o dataframe
        for index,row in df.iterrows(): #df_filtrado
            if "Professor" in row['cargo']:
                data_marco = date(2020, 4, 28)
                tipo_cargo = "Prof"
            else:
                data_marco = date(2020,7,30)
                tipo_cargo = "Admin"
            inicio = row['data_inicio']
            vinculo_id = row['id']
            
            lista_quinquenios=[]
            resultado = pd.DataFrame(columns=['vinculo_id','ordem_quinquenio','inicio','fim','status_q','justificativa'])
            justificativa = ''
            ordem = 0
            fim = inicio + relativedelta(years=5) - relativedelta(days=1)
            status= ""
            inicio_de_cargo=inicio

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
                    "LAC" : 0,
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
                    'usufruida': False,
                    'tipo_cargo':tipo_cargo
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

            #Conta a quantidade de meses usufruídos da Licença Prêmio
            
            meses_lp_usufruidos = checar_lp_meses([vinculo_id])
            meses_adquiridos = len(lista_quinquenios)*3
            diferenca = relativedelta(date.today(), inicio_de_cargo)
            tempo_de_cargo = diferenca.years + (diferenca.months / 12)


            yield {
                    'usuario_id':usuario_id,
                    'vinculo_id_calculado': vinculo_id,
                    'descricao':descricao,
                    "meses_adquiridos": meses_adquiridos,
                    "meses_usufruidos": meses_lp_usufruidos,
                    "tempo_de_cargo": tempo_de_cargo,
                    "tipo_cargo": tipo_cargo,
                    'quinquenios':lista_quinquenios,
            }

    except (RequestException, Timeout,Exception) as e:
        print(f"Erro ao conectar a API: {e}")

def formatar_tempo(segundos):
    minutos, segundos = divmod(int(segundos), 60)
    horas, minutos = divmod(minutos, 60)
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"

def barra_progresso(progresso, tamanho=20):
    preenchido = int(tamanho * progresso)
    vazio = tamanho - preenchido
    return f"[{'█' * preenchido}{'-' * vazio}]"

def enviar_em_lotes(df, usuario_id, batch_size, requests_session):

    # calcular_quinquenios devolve um generator → não consuma tudo de uma vez
    dados = calcular_quinquenios(df, usuario_id)

    # como você percorre o df linha a linha, o total de registros é len(df)
    total_registros = len(df)
    total_lotes = math.ceil(total_registros / batch_size)

    print("Total de lotes:", total_lotes, flush=True)

    inicio_geral = time.time()

    # aqui o generator é consumido AOS POUCOS, à medida que os lotes são criados
    for i, lote in enumerate(batched(dados, batch_size), start=1):
        lote = list(lote)  # transforma o batch em lista

        print(f"\nProcessando lote {i}/{total_lotes} - {len(lote)} vínculos", flush=True)

        payload = {
            "usuario_id": usuario_id,
            "data": lote,
        }

        try:
            resp = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_quinquenios",
                json=payload,
                timeout=120
            )
            resp.raise_for_status()
            print("Lote enviado com sucesso", flush=True)

        except (RequestException, Timeout, Exception) as e:
            print(f"Falha ao enviar lote {i}: {e}", flush=True)
            continue

        # ---- PROGRESSO / ETA ----
        progresso = i / total_lotes
        percentual = progresso * 100
        barra = barra_progresso(progresso)

        tempo_gasto = time.time() - inicio_geral
        tempo_medio_por_lote = tempo_gasto / i
        tempo_restante = tempo_medio_por_lote * (total_lotes - i)

        print(f"{barra} {percentual:.2f}% | ETA: {formatar_tempo(tempo_restante)}", flush=True)

    tempo_total = time.time() - inicio_geral
    print(f"\nFinalizado em {formatar_tempo(tempo_total)}", flush=True)


    

if __name__ == "__main__":
#     # Cria um contexto do Flask para accessar o banco de dados"
#     app = create_context()
#     with app.app_context():


    vinculo = 239494 #243838 #23082
    lista_vinculos = [254592,239494,243838]
    
    #Filtra o dataframe

    #df=df[df['vinculo'].isin(lista_vinculos)]
    #df=df[df['vinculo'] == vinculo]

    usuario_id = 124  #UserID placeholder
    #Envia pacotes de 100 em 100
    tamanho_do_lote = 100

    enviar_em_lotes(df, usuario_id, tamanho_do_lote, requests_session)



