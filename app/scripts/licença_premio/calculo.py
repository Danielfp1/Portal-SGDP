import sys
import os
import traceback
import time
import math
import pandas as pd
from itertools import groupby
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from requests import RequestException, Timeout
from itertools import islice
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.requests import requests_session
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor

string_de_conexao = os.getenv('DATABASE_URI')
engine = create_engine(string_de_conexao)

API_TIMEOUT = 60

# Lista global para acumular erros e exibir/gravar no final
erros_processamento = []


def registrar_erro(origem, mensagem, vinculo_id=None, lote=None, traceback=None):
    """Registra um erro para relatório ao final do processamento."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "origem": origem,
        "mensagem": mensagem,
    }
    if vinculo_id is not None:
        entry["vinculo_id"] = vinculo_id
    if lote is not None:
        entry["lote"] = lote
    if traceback is not None:
        entry["traceback"] = traceback
    erros_processamento.append(entry)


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
    WHERE sc.id IN (1, 2, 3, 4, 5, 6, 7, 8)
        AND (sv.data_fim IS NULL OR sv.data_fim > GETDATE())
        AND (sv.data_inicio < '2015-04-28')
    """,
    engine
)

df_TODOS = pd.read_sql_query(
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
        "DISP" : 30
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
    Retorna a quantidade TOTAL de meses calculados a partir de dias
    (30 dias = 1 mês, incluindo o dia inicial em cada intervalo)
    """
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
            json={"vinculos_id": lista_vinculos_id},
            timeout=API_TIMEOUT
        )
        response.raise_for_status()

        data = response.json()
        # Se a API retornar 200 mas com status "error" no JSON, trata como falha
        if isinstance(data, dict) and data.get("status") == "error":
            msg = data.get("message", "") or data.get("traceback", "")
            tb = data.get("traceback")
            vinculo_id = lista_vinculos_id[0] if len(lista_vinculos_id) == 1 else None
            registrar_erro("buscar_lp_usufruidas", msg, vinculo_id=vinculo_id, traceback=tb)
            print(f"Erro em buscar_lp_usufruidas: {data.get('message', '')}", flush=True)
            print(f"Traceback da API: {data.get('traceback', '')}", flush=True)
            return 0

        itens = data if isinstance(data, list) else []
    except (RequestException, Timeout, Exception) as e:
        vinculo_id = lista_vinculos_id[0] if len(lista_vinculos_id) == 1 else None
        tb_resp = None
        if hasattr(e, 'response') and e.response is not None and e.response.content:
            try:
                body = e.response.json()
                tb_resp = body.get("traceback")
            except Exception:
                pass
        registrar_erro("buscar_lp_usufruidas", str(e), vinculo_id=vinculo_id, traceback=tb_resp or traceback.format_exc())
        print(f"Erro ao buscar LP usufruídas: {e}", flush=True)
        if hasattr(e, 'response') and e.response is not None and e.response.content:
            try:
                body = e.response.json()
                if body.get("traceback"):
                    print(f"Traceback da API: {body.get('traceback')}", flush=True)
            except Exception:
                print(f"Resposta da API: {e.response.text[:500]}", flush=True)
        return 0

    # Garante ordenação cronológica
    itens = sorted(itens, key=lambda x: x.get("data_de_inicio", ""))

    total_dias = 0

    for item in itens:
        inicio = item.get("data_de_inicio")
        if not inicio:
            continue
        if isinstance(inicio, str):
            inicio = datetime.strptime(inicio, "%Y-%m-%d").date()

        fim = item.get("data_de_termino")
        if not fim:
            continue
        if isinstance(fim, str):
            fim = datetime.strptime(fim, "%Y-%m-%d").date()

        # Calcula o total de dias incluindo o dia inicial
        dias_intervalo = (fim - inicio).days + 1
        total_dias += dias_intervalo

    # Converte dias para meses (30 dias = 1 mês) com arredondamento
    total_meses = round(total_dias / 30)

    return total_meses


def normalizar_intervalos(lista):
    """
    - Remove afastamentos sujeito_confirmacao=True que se sobrepõem a algum False.
    - Mescla intervalos sobrepostos quando ambos são sujeito_confirmacao=False.
    """
    def parse(a):
        a = dict(a)  # cópia para não alterar o original
        a["_inicio"] = datetime.strptime(a["data_de_inicio"], "%Y-%m-%d").date()
        a["_fim"]    = datetime.strptime(a["data_de_termino"], "%Y-%m-%d").date()
        return a

    def overlap(a, b):
        # a e b já com _inicio e _fim em date
        return a["_inicio"] <= b["_fim"] and b["_inicio"] <= a["_fim"]

    # Converte datas
    itens = [parse(a) for a in lista]

    # Ordena por tipo, início, fim
    itens.sort(key=lambda x: (x.get("tipo_afastamento") or "", x["_inicio"], x["_fim"]))

    resultado_final = []

    # Trata separado por tipo de afastamento
    for tipo, grupo in groupby(itens, key=lambda x: x.get("tipo_afastamento")):
        grupo = list(grupo)

        falsos      = [g for g in grupo if not g.get("sujeito_confirmacao", False)]
        verdadeiros = [g for g in grupo if g.get("sujeito_confirmacao", False)]

        # 1) Joga fora os True que se sobrepõem a algum False
        verdadeiros_filtrados = []
        for v in verdadeiros:
            if any(overlap(v, f) for f in falsos):
                # há um False com intervalo sobreposto -> ignora esse True
                continue
            verdadeiros_filtrados.append(v)

        grupo_filtrado = falsos + verdadeiros_filtrados
        grupo_filtrado.sort(key=lambda x: x["_inicio"])

        # 2) Mescla sobreposições entre False/False
        merged = []
        for item in grupo_filtrado:
            if not merged:
                merged.append(item)
                continue

            last = merged[-1]

            # Só mescla se os dois forem sujeito_confirmacao=False e tiver sobreposição
            if (not last.get("sujeito_confirmacao", False)
                and not item.get("sujeito_confirmacao", False)
                and item["_inicio"] <= last["_fim"]):
                
                # Mescla ajustando o fim
                if item["_fim"] > last["_fim"]:
                    last["_fim"] = item["_fim"]
                    last["data_de_termino"] = last["_fim"].strftime("%Y-%m-%d")
            else:
                merged.append(item)

        resultado_final.extend(merged)

    # Ordena geral por data de início e remove campos auxiliares
    resultado_final.sort(key=lambda x: x["_inicio"])
    for r in resultado_final:
        r.pop("_inicio", None)
        r.pop("_fim", None)

    return resultado_final


def calcular_quinquenios(df, usuario_id):
    try:
        # Busca todas as datas de nascimento para atribuir idade dias aos servidores
        # Consulta em lotes para não estourar limite de parâmetros do SQL Server (pyodbc)
        cpfs_unicos = df['cpf'].unique().tolist()
        TAMANHO_LOTE_CPF = 1500
        servidores = []
        for i in range(0, len(cpfs_unicos), TAMANHO_LOTE_CPF):
            lote = cpfs_unicos[i : i + TAMANHO_LOTE_CPF]
            servidores.extend(Servidor.query.filter(Servidor.cpf.in_(lote)).all())
        datas_nacimento_por_cpf = {servidor.cpf: servidor.data_nascimento for servidor in servidores}
        
        tipo_cargo = None
        tempo_de_servico = None
        inicio_de_cargo = None
        idade_dias = None
        # Percorre o dataframe
        for index, row in df.iterrows():  # df_filtrado
            if "Professor" in row['cargo']:
                data_marco = date(2020, 4, 28)
                tipo_cargo = "Prof"
            else:
                data_marco = date(2020, 7, 30)
                tipo_cargo = "Admin"
            inicio = row['data_inicio']
            vinculo_id = row['id']
            
            # AVERBAÇÃO
            dias_de_averbacao = 0
            data_marco_original = None

            try:
                response_averb = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_averbacoes",
                    json={'vinculo_id': vinculo_id},
                    timeout=API_TIMEOUT
                )
                response_averb.raise_for_status()

                resposta_averb = response_averb.json()
                # Verificação da resposta
                if resposta_averb.get("status") == "error":
                    msg = resposta_averb.get("message", "") or resposta_averb.get("traceback", "")
                    registrar_erro("averbacao", msg, vinculo_id=vinculo_id, traceback=resposta_averb.get("traceback"))
                    print(f"Erro na busca de averbação (vinculo {vinculo_id}): {resposta_averb.get('traceback', '')}", flush=True)
                    continue

                averbacoes_data = resposta_averb.get('data', [])
                # averbacoes = normalizar_intervalos(resposta_averb['data'])
            except (RequestException, Timeout, Exception) as e:
                registrar_erro("averbacao", str(e), vinculo_id=vinculo_id, traceback=traceback.format_exc())
                print(f"Erro ao buscar averbações (vinculo {vinculo_id}): {e}", flush=True)
                continue

            dias_de_averbacao = 0
            if len(averbacoes_data) > 0:
                for averbacao in averbacoes_data:
                    # Converte em tipo date
                    inicio_averb = datetime.strptime(averbacao['data_de_inicio'], "%Y-%m-%d").date()
                    fim_averb = datetime.strptime(averbacao['data_de_termino'], "%Y-%m-%d").date()
                    # Conta quantos dias úteis
                    dias_de_averbacao += (fim_averb - inicio_averb).days + 1
            
            data_marco_original = data_marco
            if dias_de_averbacao > 0:
                data_marco = data_marco + timedelta(days=dias_de_averbacao)

            lista_quinquenios = []
            resultado = pd.DataFrame(columns=['vinculo_id', 'ordem_quinquenio', 'inicio', 'fim', 'status_q', 'justificativa'])
            justificativa = ''
            ordem = 0
            fim = inicio + relativedelta(years=5) - relativedelta(days=1)
            status = ""
            inicio_de_cargo = inicio

            status_ultimo = None
            while pd.Timestamp(fim) < pd.Timestamp(data_marco):
                inicio_str = inicio.strftime("%Y-%m-%d")
                fim_str = fim.strftime("%Y-%m-%d")
                
                try:
                    response = requests_session.post(
                        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_afastamentos_lp_novo",
                        json={
                            'vinculo_id': vinculo_id,
                            'inicio': inicio_str,
                            'fim': fim_str
                        },
                        timeout=API_TIMEOUT
                    )
                    response.raise_for_status()

                    resposta = response.json()
                    # Verificação da resposta
                    if resposta.get("status") == "error":
                        msg = resposta.get("message", "") or resposta.get("traceback", "")
                        registrar_erro("afastamentos", msg, vinculo_id=vinculo_id, traceback=resposta.get("traceback"))
                        print(f"Erro na busca de afastamentos (vinculo {vinculo_id}): {resposta.get('traceback', '')}", flush=True)
                        break

                    afastamentos_data = resposta.get('data', [])
                except (RequestException, Timeout, Exception) as e:
                    registrar_erro("afastamentos", str(e), vinculo_id=vinculo_id, traceback=traceback.format_exc())
                    print(f"Erro ao buscar afastamentos (vinculo {vinculo_id}): {e}", flush=True)
                    break

                licencas = {
                    "LIP": 0,
                    "LAC": 0,
                    "LMB": 0,
                    "LMA": 0,
                    "DISP": 0,
                    "VERIFICAR": 0
                }

                if len(afastamentos_data) > 0:
                    afast_cont = 0
                    afastamentos = normalizar_intervalos(afastamentos_data)
                    for afastamento in afastamentos:
                        afast_cont += 1
                        # Converte em tipo date
                        inicio_afast = datetime.strptime(afastamento['data_de_inicio'], "%Y-%m-%d").date()
                        fim_afast = datetime.strptime(afastamento['data_de_termino'], "%Y-%m-%d").date()
                        tipo_afastamento = afastamento.get('tipo_afastamento')
                        dias = (fim_afast + relativedelta(days=1) - inicio_afast).days
                        
                        # Caso o tipo do afastamento não interferir na contagem de dias
                        if tipo_afastamento in licencas:
                            licencas[tipo_afastamento] += dias
                            
                        status = calcular_status(licencas)

                        if status == "INTERROMPIDO":
                            fim = fim_afast
                            justificativa = afastamento.get('tipo_afastamento', '')
                            total_dias = sum(licencas.values())
                            break
                        else:
                            total_dias = sum(licencas.values())
                   
                    if status != "INTERROMPIDO":
                        fim = fim + relativedelta(days=total_dias)
                    # print(ordem,"º quinquenio")
                    # print(afast_cont," afastamento(s)")
                    # print(total_dias," dia(s)\n")
                else:
                    # Se vetor estiver vazio, não existe afastamento e a data fim não será alterada.
                    status = "ADQUIRIDO"

                # Se não for o primeiro quinquenio, verificar o status do último: se for diferente de "INTERROMPIDO", somar no contador
                if not status_ultimo or status_ultimo != "INTERROMPIDO":
                    ordem += 1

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
                    'tipo_cargo': tipo_cargo
                }
                resultado = pd.concat([resultado, pd.DataFrame([nova_linha])], ignore_index=True)
                lista_quinquenios.append(nova_linha)

                justificativa = ''
                inicio = fim + relativedelta(days=1)
                fim += relativedelta(years=5) 

            # ========== MARCAR SE AVERBAÇÃO COMPLETOU ==========
            if dias_de_averbacao > 0:
                adquiridos = [q for q in lista_quinquenios if "ADQUIRIDO" in (q.get('status_q') or "")]
                if adquiridos:
                    ultimo = adquiridos[-1]
                    fim_ultimo = datetime.strptime(ultimo['fim'], "%Y-%m-%d").date()

                    if fim_ultimo > data_marco_original:
                        texto_averb = f"AVERBAÇÃO: {dias_de_averbacao} dias"
                        if ultimo.get('justificativa'):
                            ultimo['justificativa'] += " | " + texto_averb
                        else:
                            ultimo['justificativa'] = texto_averb

            # Monta string da descrição
            partes_descricao = [
                f"{q['ordem_quinquenio']}º | {(q.get('status_q') or '').strip()} | {(q.get('justificativa') or '').strip()}"
                for q in lista_quinquenios
            ]
            descricao = "\n".join(p for p in partes_descricao if p)

            # Conta a quantidade de meses usufruídos da Licença Prêmio
            meses_lp_usufruidos = checar_lp_meses([vinculo_id])
            meses_adquiridos = [quinquenio for quinquenio in lista_quinquenios if "ADQUIRIDO" in (quinquenio.get('status_q') or "")]
            meses_adquiridos = len(meses_adquiridos) * 3
            tempo_de_servico = (date.today() - inicio_de_cargo).days 
            
            # Idade dias do servidor
            cpf_servidor = row['cpf']
            data_nascimento = datas_nacimento_por_cpf.get(cpf_servidor)
            
            if data_nascimento:
                idade_dias = (date.today() - data_nascimento).days
            else:
                idade_dias = None 

            yield {
                'usuario_id': usuario_id,
                'vinculo_id_calculado': vinculo_id,
                'descricao': descricao,
                "meses_adquiridos": meses_adquiridos,
                "meses_usufruidos": meses_lp_usufruidos,
                "tempo_de_servico": tempo_de_servico,
                "idade_dias": idade_dias,
                "tipo_cargo": tipo_cargo,
                'quinquenios': lista_quinquenios,
            }

    except (RequestException, Timeout, Exception) as e:
        registrar_erro("api", str(e), traceback=traceback.format_exc())
        print(f"Erro ao conectar a API: {e}", flush=True)


def formatar_tempo(segundos):
    minutos, segundos = divmod(int(segundos), 60)
    horas, minutos = divmod(minutos, 60)
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"


def barra_progresso(progresso, tamanho=20):
    preenchido = int(progresso * tamanho)
    vazio = tamanho - preenchido
    return f"[{'█' * preenchido}{'-' * vazio}]"


def enviar_em_lotes(df, usuario_id, batch_size, requests_session):
    erros_processamento.clear()

    # calcular_quinquenios devolve um generator → não consuma tudo de uma vez
    dados = calcular_quinquenios(df, usuario_id)
    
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

        resp = None
        try:
            resp = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_quinquenios",
                json=payload,
                timeout=120
            )
            data = resp.json() if resp.content else {}
            if data.get("status") == "error":
                msg = data.get("message", "") or data.get("traceback", "")
                registrar_erro("incluir_lote", msg, lote=i, traceback=data.get("traceback"))
                print(f"Falha ao enviar lote {i}: {data.get('message', '')}", flush=True)
                print(f"Traceback da API: {data.get('traceback', '')}", flush=True)
                continue
            resp.raise_for_status()
            print("Lote enviado com sucesso", flush=True)
        except (RequestException, Timeout, Exception) as e:
            tb_val = None
            if resp is not None and resp.content:
                try:
                    body = resp.json()
                    tb_val = body.get("traceback")
                except Exception:
                    pass
            registrar_erro("incluir_lote", str(e), lote=i, traceback=tb_val or traceback.format_exc())
            print(f"Falha ao enviar lote {i}: {e}", flush=True)
            if resp is not None and resp.content:
                try:
                    body = resp.json()
                    if body.get("traceback"):
                        print(f"Traceback da API: {body.get('traceback')}", flush=True)
                except Exception:
                    print(f"Resposta da API: {resp.text[:500]}", flush=True)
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

    # Relatório de erros no final
    if erros_processamento:
        n = len(erros_processamento)
        print(f"\n========== ERROS NO PROCESSAMENTO ({n} erro(s)) ==========", flush=True)
        for idx, err in enumerate(erros_processamento, start=1):
            origem = err.get("origem", "")
            msg = err.get("mensagem", "")
            vinculo_id = err.get("vinculo_id")
            lote = err.get("lote")
            tb = err.get("traceback")
            partes = [f"  [{idx}] origem={origem}", f"mensagem={msg[:200]}" + ("..." if len(msg) > 200 else "")]
            if vinculo_id is not None:
                partes.append(f"vinculo_id={vinculo_id}")
            if lote is not None:
                partes.append(f"lote={lote}")
            print(" | ".join(partes), flush=True)
            if tb:
                print(f"      traceback: {tb[:300]}" + ("..." if len(tb) > 300 else ""), flush=True)
        # Grava JSON com timestamp para automação/banco futuramente
        nome_arquivo = f"erros_licenca_premio_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        script_dir = os.path.dirname(os.path.abspath(__file__))
        caminho_erros = os.path.join(script_dir, nome_arquivo)
        try:
            import json
            with open(caminho_erros, "w", encoding="utf-8") as f:
                json.dump(erros_processamento, f, ensure_ascii=False, indent=2)
            print(f"\nErros gravados em: {caminho_erros}", flush=True)
        except Exception as ex:
            print(f"\nNão foi possível gravar arquivo de erros: {ex}", flush=True)


if __name__ == "__main__":
    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # lista_vinculos = [239884
        #                   ]

        # Filtra o dataframe
        # df_TODOS = df_TODOS[df_TODOS['vinculo'].isin(lista_vinculos)]
        # df_filtrado = df[df['vinculo'].isin(lista_vinculos)]

        usuario_id = 124  # UserID placeholder

        # Envia pacotes de 100 em 100
        tamanho_do_lote = 100
        enviar_em_lotes(df, usuario_id, tamanho_do_lote, requests_session)
        # enviar_em_lotes(df_filtrado, usuario_id, tamanho_do_lote, requests_session)
