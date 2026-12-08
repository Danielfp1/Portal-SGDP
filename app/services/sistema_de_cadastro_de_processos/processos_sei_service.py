import logging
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
                logging.error(f"Erro em _obter_sigla_sei_por_nome: {req_err}\n{traceback.format_exc()}")
                continue

        print("DEBUG: Percorreu todas as unidades e não encontrou o usuário.")     
        return None

    except Exception as e:
        logging.error(f"Erro em _obter_sigla_sei_por_nome: {e}\n{traceback.format_exc()}")
        return None

def listar_processos_por_unidade_e_atribuicao(servidor_id, page=1, per_page=15, search_query=None, filtro_ano=None, filtro_mes=None, filtro_dia=None, filtro_novos=None, filtro_unidade=None, filtro_sem_cpf=None):
    """
    Orchestrates the search:
    1. Gets server units.
    2. Calculates Sigla.
    3. Calls API with ALL filters.
    """
    try:
        # 1. Get Units
        url_unidades = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_codigos_unidades_servidor"
        resp_unidades = requests_session.post(url_unidades, json={"servidor_id": servidor_id})
        
        lista_codigos_sei = []
        if resp_unidades.ok:
            data_u = resp_unidades.json()
            if data_u.get("status") == "success":
                lista_codigos_sei = data_u.get("lista_codigos", [])
        
        if not lista_codigos_sei:
            lista_codigos_sei = "SEDUC/SUAP-06631"

        # 2. Calculate Sigla
        nome_servidor = session["servidor"]["nome"]
        sigla_atribuicao = _obter_sigla_sei_por_nome(nome_servidor, lista_codigos_sei)

        # 3. Choose API Route
        ids_ver_tudo = [36006, 39733, 42446, 24650, 36865, 517644]
        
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
            "filtro_unidade": filtro_unidade,
            "filtro_sem_cpf": filtro_sem_cpf
        }

        if servidor_id in ids_ver_tudo:
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/listar_todos_processos_sei"
            payload["unidade_alvo"] = "SEDUC/SUAP-06631"
        else:
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/listar_processos_sei"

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
        logging.error(f"Erro em listar_processos_por_unidade_e_atribuicao: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}