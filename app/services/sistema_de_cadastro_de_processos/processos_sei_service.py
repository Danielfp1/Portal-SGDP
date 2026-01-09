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

def listar_processos_por_unidade_e_atribuicao(servidor_id, page=1, per_page=15, search_query=None):
    """
    Orquestra a busca:
    1. Pede à API as unidades do servidor (Models).
    2. Calcula a Sigla localmente (Portal Auth).
    3. Pede à API os processos filtrados (Models).
    """
    try:
        # PASSO 1: Buscar lista de unidades na API
        url_unidades = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_codigos_unidades_servidor"
        resp_unidades = requests_session.post(url_unidades, json={"servidor_id": servidor_id})
        
        lista_codigos_sei = []
        if resp_unidades.ok:
            data_u = resp_unidades.json()
            if data_u.get("status") == "success":
                lista_codigos_sei = data_u.get("lista_codigos", [])
        
        # Se falhou ou vazio, unidade: SEDUC/SUAP-06631 por padrão
        if not lista_codigos_sei:
            lista_codigos_sei = "SEDUC/SUAP-06631"

        # PASSO 2: Calcular Sigla Localmente
        # Precisamos do nome do servidor. Podemos pegar da sessão do Portal.
        nome_servidor = session["servidor"]["nome"]
        sigla_atribuicao = _obter_sigla_sei_por_nome(nome_servidor, lista_codigos_sei)

        ids_ver_tudo = [36006, 39733]

        if servidor_id in ids_ver_tudo:
            # ROTA NOVA: Busca TUDO da unidade específica
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/listar_todos_processos_sei"
            payload = {
                "servidor_id": servidor_id,
                "unidade_alvo": "SEDUC/SUAP-06631", # Hardcoded conforme solicitado
                "page": page,
                "per_page": per_page,
                "search_query": search_query,
                "sigla_atribuicao": sigla_atribuicao
            }
        else:
            # ROTA ANTIGA: Comportamento padrão
            url_processos = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/listar_processos_sei"
            payload = {
                "servidor_id": servidor_id,
                "page": page,
                "per_page": per_page,
                "search_query": search_query,
                "sigla_atribuicao": sigla_atribuicao
            }

        # Executa a requisição (Comum para os dois casos)
        response = requests_session.post(url_processos, json=payload)

        if response.ok:
            data = response.json()
            
            # HIGIENIZAÇÃO DOS DADOS
            # Verifica se existem itens e percorre para limpar "None"
            if "processos" in data and "items" in data["processos"]:
                for processo in data["processos"]["items"]:
                    for key, value in processo.items():
                        # Se for None (tipo) ou "None" (string), vira vazio
                        if value is None or str(value) == "None":
                            processo[key] = ""
            # -------------------------------------------------------

            return data
        else:
            return {"status": "error", "message": f"Erro na API de Processos: {response.status_code}"}

    except Exception as e:
        print(traceback.format_exc())
        return {"status": "error", "message": str(e)}