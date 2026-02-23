import os
import sys
import re
from collections import Counter
from winreg import SetValue
from requests.exceptions import RequestException, Timeout

from sqlalchemy import select, distinct, func, update

# Adiciona o path para importar módulos locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session

# Imports dos modelos
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor

# URL da API SEI
URL_API_SEI = "https://sgdp.dev.educacao.go.gov.br/api/sei_api/consultar_procedimento"


def buscar_processos_da_data(data):
    """
    Retorna todos os processos da última data, já filtrados por unidade e tipo.
    """
    stmt = (
        select(ProcessosSEI.processo, ProcessosSEI.interessados)
        .where(
            ProcessosSEI.unidade == "SEDUC/SUAP-06631",
            ProcessosSEI.tipo.in_(["Aposentadoria"]),  
            ProcessosSEI.data == data,
        )
    )

    resultados = db.session.execute(stmt).all()

    # Transformar em lista de dicionários para facilitar
    return [
        {
            "processo": row.processo,
            "interessado": (row.interessados or "").strip() if row.interessados else ""
        }
        for row in resultados
    ]


def buscar_servidores_dos_processos(nomes_processos):
    """
    Para cada nome dos processos, verifica quantos servidor_id distintos existem.
    Retorna um dicionário: {nome: quantidade_de_servidor_id_distintos}
    """
    # Para cada nome, contar quantos servidor_id distintos existem no ranking
    contagem = {}
    servidores_nao_encontrados = []
    for nome in nomes_processos:
        print(f"Buscando servidores para o nome: {nome}")
        # Buscar servidor_id distintos que têm esse nome no ranking
        stmt = (
            select(Servidor.id)
            .select_from(RankingLP)
            .join(Vinculo, RankingLP.vinculo_id == Vinculo.id)
            .join(Servidor, Vinculo.servidor_id == Servidor.id)
            .where(Servidor.nome == nome)
            .where(RankingLP.processo_aposentadoria.is_(None))
            .distinct()
        )
        
        resultados = db.session.execute(stmt).all()
        # Contar quantos servidor_id distintos têm esse nome
        contagem[nome] = len(resultados)
        if len(resultados) == 0:
            servidores_nao_encontrados.append(nome)
    return contagem,servidores_nao_encontrados


def buscar_vinculo_ids_homonimos(nome):
    """
    Busca todos os vinculo_id dos servidores com o mesmo nome (homônimos).
    Retorna uma lista de vinculo_id.
    """
    stmt = (
        select(RankingLP.vinculo_id)
        .select_from(RankingLP)
        .join(Vinculo, RankingLP.vinculo_id == Vinculo.id)
        .join(Servidor, Vinculo.servidor_id == Servidor.id)
        .where(Servidor.nome == nome)
    )
    
    resultados = db.session.execute(stmt).all()
    return [row[0] for row in resultados]


def verificar_homonimos_servidores(contagem_servidores, nome):
    """
    Verifica se há homônimos: se há mais de um servidor_id com o mesmo nome.
    Retorna True se houver homônimos, False caso contrário.
    """
    return contagem_servidores.get(nome, 0) > 1


def identificar_pelo_nome(processos):
    """
    Para cada registro atualiza SGDP_SISTEMA_LP_RANKING
    colocando o número do processo na coluna 'processo_aposentadoria', usando vinculo_id.

    """
    # Buscar servidores relacionados aos processos 
    nomes_processos = [p.get("interessado") or p.get("nome") for p in processos if p.get("interessado")]
    
    contagem_servidores,servidores_nao_encontrados = buscar_servidores_dos_processos(nomes_processos)
    
    print(f"Servidores encontrados no ranking: {len(contagem_servidores)}")
    
    ignorados_homonimos = 0

    if len(contagem_servidores) == 0:
        print("Nenhum servidor encontrado no ranking.")
        return []
    
    resultados = []
    for p in processos:
        nome = p.get("interessado") or p.get("nome")
        numero_processo = p.get("processo")
        
        # Verificar se há homônimos: mais de um servidor_id com o mesmo nome
        if verificar_homonimos_servidores(contagem_servidores, nome):
            # Buscar e mostrar os vinculo_ids dos homônimos
            vinculo_ids = buscar_vinculo_ids_homonimos(nome)
            vinculo_ids_str = ", ".join(map(str, vinculo_ids))
            print(f"  Ignorando {nome}: há homônimos (mais de um servidor_id com esse nome)")
            print(f"        Processo: {numero_processo}!!!!!")
            print(f"    Vinculo IDs encontrados: {vinculo_ids_str}")
            ignorados_homonimos += 1
            continue
        
        # Buscar todos os vinculo_id através do nome do servidor
        # JOIN: ranking -> vinculo -> servidor
        stmt_select = (
            select(RankingLP.vinculo_id)
            .select_from(RankingLP)
            .join(Vinculo, RankingLP.vinculo_id == Vinculo.id)
            .join(Servidor, Vinculo.servidor_id == Servidor.id)
            .where(Servidor.nome == nome)
            .where(RankingLP.processo_aposentadoria.is_(None))
        )
        
        vinculos = db.session.execute(stmt_select).all()
        for v in vinculos:
            resultados.append({"vinculo_id": v[0], "processo": numero_processo})
    
    return resultados


def formatar_e_validar_cpf(cpf_raw):
    """
    Formata o CPF para XXX.XXX.XXX-XX e valida.
    Retorna o CPF formatado se válido, None caso contrário.
    """
    if not cpf_raw:
        return None
    
    # Remove caracteres não numéricos
    cpf = re.sub(r'\D', '', str(cpf_raw))
    
    # CPF deve ter 11 dígitos
    if len(cpf) != 11:
        return None
    
    # Verifica se todos os dígitos são iguais (CPF inválido)
    if cpf == cpf[0] * 11:
        return None
    
    # Validação do primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[9]):
        return None
    
    # Validação do segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[10]):
        return None
    
    # Formata o CPF: XXX.XXX.XXX-XX
    cpf_formatado = f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    return cpf_formatado


def buscar_cpf_por_processo(numero_processo):
    """
    Consulta a API SEI para obter o CPF (Sigla) do interessado pelo número do processo.
    Retorna o CPF se encontrado, None caso contrário.
    """
    payload = {
        "IdUnidade": "06631",
        "ProtocoloProcedimento": str(numero_processo),
        "SinRetornarInteressados": "S"
    }
    
    try:
        resp = requests_session.post(URL_API_SEI,
            json=payload,
            timeout=120
        )
        resp.raise_for_status()
        
        data = resp.json()
        
        if data.get("status") == "success":
            interessados = data.get("data", {}).get("Interessados", [])
            if interessados:
                # Pega o CPF do interessado
                cpf_raw = interessados[0].get("Sigla")
                cpf = formatar_e_validar_cpf(cpf_raw)
                if cpf==None:
                    print(f"  Sigla não é um CPF: {cpf_raw}")
                return cpf
        
        return None
    except (RequestException, Timeout, Exception) as e:
        print(f"  Erro ao consultar API para processo {numero_processo}: {e}", flush=True)
        return None


def identificar_pelo_numero_processo(processos):
    """
    Para cada processo, limpa o interessado e busca o CPF pela API.
    Separa em duas listas: processos com CPF encontrado e processos sem CPF.
    """
    processos_com_cpf = []
    processos_sem_cpf = []
    
    for p in processos:
        numero_processo = p["processo"]
        nome = p["interessado"]
        
        
        # Buscar CPF pela API
        print(f"  Consultando API para processo: {numero_processo}...")
        cpf = buscar_cpf_por_processo(numero_processo)
        
        if cpf:
            processos_com_cpf.append({
                "processo": numero_processo,
                "interessado": nome,
                "cpf": cpf
            })
            print(f"    CPF encontrado: {cpf}")
        else:
            processos_sem_cpf.append({
                "processo": numero_processo,
                "interessado": nome,
                "cpf": None
            })
            print(f"    CPF não encontrado")

    return processos_sem_cpf, processos_com_cpf


def colocar_processo_de_aposentadoria(resultados):
    atualizados = 0
    for resultado in resultados:
        vinculo_id = resultado["vinculo_id"]
        processo = resultado["processo"]
        stmt_update = (
            update(RankingLP)
            .where(RankingLP.vinculo_id == vinculo_id)
            .values(processo_aposentadoria=processo)
        )
        db.session.execute(stmt_update)
        atualizados += 1
    db.session.commit()
    print(f"\nAtualizados: {atualizados}")


def buscar_servidores_do_ranking():
    """
    Busca todos os servidores do ranking.
    Retorna uma lista de servidores com o cpf e nome.
    """
    stmt = (
        select(Servidor.nome, Servidor.cpf)
        .select_from(RankingLP)
        .join(Vinculo, RankingLP.vinculo_id == Vinculo.id)
        .join(Servidor, Vinculo.servidor_id == Servidor.id)
        .where(RankingLP.processo_aposentadoria.is_(None))
    ).distinct()

    resultados = db.session.execute(stmt).all()

    return [
    {
        "nome": row.nome,
        "cpf": row.cpf
    }
    for row in resultados
    ]

def buscar_servidores_nos_processos(servidoresLP, processos_com_cpf):
    """
    Busca os servidores do ranking que possuem os CPFs encontrados nos processos.
    Retorna uma lista de servidores com o nome e cpf.
    """
    servidores_com_porcessos = []
    for servidor in servidoresLP:
        if servidor["cpf"] in [p["cpf"] for p in processos_com_cpf]:
            servidores_com_porcessos.append(servidor)

    return servidores_com_porcessos
def main():

    app = create_context()
    with app.app_context():
        # 1) Buscar última data mais recente
        subquery = (
            select(distinct(ProcessosSEI.data).label("dt"))
            .where(
                ProcessosSEI.unidade == "SEDUC/SUAP-06631",
                ProcessosSEI.tipo.in_(["Aposentadoria"]),
            )
            .subquery()
        )

        stmt = (
            select(subquery.c.dt)
            .order_by(subquery.c.dt.desc())
            .limit(1)
        )

        result = db.session.execute(stmt).scalar_one_or_none()

        ultima_data = result
        print(f"Última data encontrada em SGDP_PROCESSOS_SEI: {ultima_data}")

        # 2) Processos dessa data
        processos = buscar_processos_da_data(ultima_data)
        print(f"Total de processos na última data: {len(processos)}")


        # NOVO 2.1: Pegar os servidores do ranking

        servidoresLP = buscar_servidores_do_ranking()
        
        # 3) Filtrar sem homônimos 

        nomes = [p["interessado"] for p in processos if p["interessado"]]
        contagem = Counter(nomes)

        # 3.1) Identificar processos para mesma pessoa
        nomes_repetidos = {nome: qtd for nome, qtd in contagem.items() if qtd > 1}
        
        if nomes_repetidos:
            print("\n" + "=" * 75)
            print("Processos que possuem o mesmo nome de interessado:")
            print("=" * 75)
            for nome, quantidade in nomes_repetidos.items():
                # Buscar todos os processos desse nome
                processos_homonimo = [p["processo"] for p in processos if p["interessado"] == nome]
                processos_str = ", ".join(processos_homonimo)
                print(f"  - {nome}: aparece {quantidade} vezes")
                print(f"    Processos: {processos_str} \n")
                
                # Percorrer e verificar qual é o processo mais novo
                processo_mais_novo  = processos_homonimo[0]
                for processo in processos_homonimo:
                    if processo < processo_mais_novo:
                        processo_mais_novo = processo
                
                # Remover o processo mais novo da lista de processos
                # Encontrar o dicionário que contém esse processo e removê-lo
                processos[:] = [p for p in processos if not (p["interessado"] == nome and p["processo"] == processo_mais_novo)]

            print("=" * 75 + "\n")
        else:
            print("Nenhum nome repetido encontrado ou não há processos para identificar.\n")



        processos_sem_cpf, processos_com_cpf = identificar_pelo_numero_processo(processos)

        print(f"\nProcessos com CPF: {len(processos_com_cpf)}")
        print(f"Processos sem CPF: {len(processos_sem_cpf)}")

        # 3.2) Consultar servidoresLp com os CPFs encontrados
        servidores_com_porcessos = buscar_servidores_nos_processos(servidoresLP, processos_com_cpf)
    
        print(f"\nServidores com processos: {len(servidores_com_porcessos)}")
                
        resultados = identificar_pelo_nome(processos_sem_cpf)

        print("\n" + "=" * 75)
        print("Indentificar pelo nome:")
        print("=" * 75)
        print(f"\n Resultados: {len(resultados)}")



        # 4) colocar o processo na coluna 'processo_aposentadoria'
        if len(resultados) > 0:
           colocar_processo_de_aposentadoria(resultados)

if __name__ == "__main__":
    main()


