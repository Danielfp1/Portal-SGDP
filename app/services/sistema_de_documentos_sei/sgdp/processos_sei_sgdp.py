import os
import traceback
from app.config.requests import requests_session
from flask import session

def _obter_sigla_sei_por_nome(nome_servidor, lista_sub_unidades):
    """
    Helper: Busca a Sigla SEI comparando o nome do servidor.
    Itera sobre TODAS as unidades vinculadas até encontrar o usuário.
    """
    try:
        # --- CORREÇÃO PRINCIPAL ---
        # Se vier apenas uma string (ex: "SEDUC/SUAP-06631"), transforma em lista.
        if isinstance(lista_sub_unidades, str):
            lista_sub_unidades = [lista_sub_unidades]
        
        if not lista_sub_unidades:
            return None
        # --------------------------

        nome_limpo = nome_servidor.strip().upper()

        # Itera sobre cada sub_unidade encontrada
        for sub in lista_sub_unidades:
            
            # 1. Extrair ID da Unidade atual
            id_unidade_sei = None
            if "-" in sub:
                try:
                    # .strip() garante que não pegue espaços em branco (ex: " 06631 ")
                    part = sub.split("-")[-1].strip()
                    if part.isdigit():
                        id_unidade_sei = part
                except:
                    continue
            
            if not id_unidade_sei:
                continue 

            # 2. Chamada API para esta unidade específica
            api_url = "https://sgdp.educacao.go.gov.br/api/sei_api/listar_usuarios"
            
            payload = {
                "IdUnidade": id_unidade_sei,
                "IdUsuario": ''
            }

            try:
                # Timeout curto para não travar se forem muitas unidades
                response = requests_session.post(api_url, json=payload, timeout=5) 
                
                if response.ok:
                    data = response.json()
                    if data.get("status") == "success" and data.get("data"):
                        lista_usuarios = data["data"]
                        
                        # 3. Comparação
                        for usuario in lista_usuarios:
                            nome_sei = usuario.get("Nome", "").strip().upper()
                            sigla = usuario.get("Sigla")
                            
                            if nome_sei == nome_limpo:
                                return sigla # Retorna assim que encontrar!
                                
            except Exception as req_err:
                print(f"DEBUG: Erro ao consultar unidade {id_unidade_sei}: {req_err}")
                continue

        print("DEBUG: Percorreu todas as unidades e não encontrou o usuário.")     
        return None

    except Exception as e:
        print(f"Erro ao buscar sigla SEI: {str(e)}")
        return None

def listar_processos_por_unidade_e_atribuicao_sgdp(servidor_id, page=1, per_page=15, search_query=None, filtro_ano=None, filtro_mes=None, filtro_dia=None, filtro_novos=None, filtro_sem_cpf=None, filtro_tipo=None):
    """
    Orchestrates the search:
    1. Gets server units.
    2. Calculates Sigla.
    3. Calls API with ALL filters.
    """
    try:
    
        lista_codigos_sei = "SEDUC/SGDP-15916"

        # 2. Calculate Sigla
        nome_servidor = session["servidor"]["nome"]
        sigla_atribuicao = _obter_sigla_sei_por_nome(nome_servidor, lista_codigos_sei)

        # 3. Choose API Route
        ids_ver_tudo = [36006, 39733, 42446, 24650, 36865]
        
        # Base Payload (Common)
        payload = {
            "servidor_id": servidor_id,
            "page": page,
            "per_page": per_page,
            "search_query": search_query,
            "sigla_atribuicao": sigla_atribuicao,
            # --- PASS FILTERS TO API ---
            "filtro_ano": filtro_ano,
            "filtro_mes": filtro_mes,
            "filtro_dia": filtro_dia,
            "filtro_novos": filtro_novos,
            "filtro_sem_cpf": filtro_sem_cpf,
            "filtro_tipo": filtro_tipo
        }

        if servidor_id in ids_ver_tudo:
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/listar_todos_processos_sei_sgdp"
            payload["unidade_alvo"] = "SEDUC/SGDP-15916"
        else:
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/listar_processos_sei_sgdp"

        # 4. Execute Request
        response = requests_session.post(url_processos, json=payload)

        if response.ok:
            data = response.json()
            # Sanitize None values
            if "processos" in data and "items" in data["processos"]:
                for processo in data["processos"]["items"]:
                    for key, value in processo.items():
                        if value is None or str(value) == "None":
                            processo[key] = ""
            return data
        else:
            return {"status": "error", "message": f"Erro na API: {response.status_code}"}

    except Exception as e:
        return {"status": "error", "message": str(e)}