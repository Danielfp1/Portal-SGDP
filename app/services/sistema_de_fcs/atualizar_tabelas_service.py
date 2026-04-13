import os
import logging

from ...scripts.monitoramento_fcs.bots.atualizar_tipada import buscar_fcs_grat, detalhar_fcs_grats, detalhar_fcs_com_var
from ...scripts.sistema_de_fcs.tipologias_fcs import tipologias
from ...config.requests import requests_session


# Lista para códigos de FCs e GRATs que não foram encontrados nas Tipologias
nao_encontradas = list()


# TODO:
    # Sem variável: 
        # Associar "id_geral", "tipo_ocorrencia", "obs", "inclusao_calculo"
    # Com variável:
        # Associar "id_geral", "tipo_ocorrencia", "inclusao_calculo"


def atualizar_tipadas():
    """
    Atualiza as tabelas Tipada e Variaveis no banco de dados.

    Returns:
        ...
    """
    # Busca todas as FCs e GRATs já existentes no banco de dados
    fcs_grats_existentes = {
        fc["id"]: (fc["cod_fc"], fc["simbolo"], fc["tipo_ocorrencia"], fc["descricao"], fc["obs"])
        for fc in buscar_tipadas()
    }
    variaveis_existentes = {
        variavel["id"]: (variavel["id_tipada"], variavel["variacao"], variavel["obs"])
        for variavel in buscar_variaveis()
    }

    # Busca as FCs e GRATs do RHNet
    fcs_sem_var, fcs_com_var, fcs_inativas = buscar_fcs_grat()
    
    # Busca os detalhes de cada FCs e GRATs sem variável do RHNet
    detalhadas_fcs_sem_var = detalhar_fcs_grats(fcs_sem_var)
    # Adiciona as chaves de Tipologias
    detalhadas_fcs_sem_var = adicionar_chaves_tipologia(detalhadas_fcs_sem_var)

    # =============================================================================================
    # ATUALIZAÇÕES
    # =============================================================================================
    # sem variações
    # =============================================================================================
    falhas = list()
    ausentes_banco = list()
    for fcs in detalhadas_fcs_sem_var:
        try:
            response = atualizar_fcs_service(fcs, fcs_grats_existentes)
            if response.get("status") == "missing":
                ausentes_banco.append(fcs)
        except Exception as e:
            logging.error(f"Erro na atualização da FCs e GRATs. Erro: atualizar_tipadas, {fcs}, {e}")
            falhas.append(fcs)
            continue

    # =============================================================================================
    # com variações
    # =============================================================================================
    # Busca os detalhes de cada FCs e GRATs com variável do RHNet
    detalhadas_fcs_com_var = detalhar_fcs_com_var(fcs_com_var)
    for fcs_var in detalhadas_fcs_com_var:
        # ({fixa}, ..., {variavel})
        for fcs in fcs_var:
            if fcs.get("variacao"):
                # Falta adicionar: id_tipada (fixa), obs "FCEGE - VAR - 1" -> "FCEGE - Tipologia - VAR 1",
                fcs["id_tipada"] = id_tipada
                fcs["variacao"] = fcs["variacao"].replace(" -", "")
                fcs["obs"] = fcs["obs"].replace(" -", "").replace("VAR", "- VAR").replace("-", "- "+str(fcs_var[0]["tipologia"])+" -")
                response = atualizar_variaveis_service(fcs, variaveis_existentes)
                if response.get("status") == "missing":
                    ausentes_banco.append(fcs)
            elif fcs.get("descricao"):
                fcs = adicionar_chaves_tipologia([fcs])[0]
                response = atualizar_fcs_service(fcs, fcs_grats_existentes)
                if response.get("status") == "missing":
                    ausentes_banco.append(fcs)
                    break
                id_tipada = response["id_tipada"]
            else:
                falhas.append(fcs)
    # =============================================================================================
    # INATIVAÇÕES
    # =============================================================================================
    inativar_fcs(fcs_inativas, fcs_grats_existentes)
    # =============================================================================================
    print(nao_encontradas)
    # [310, 313, 416, 417, 422, 428, 429, 433, 436, 450, 453, 454, 455]


def buscar_tipadas():
    """
    Busca as tipadas presente no banco de dados (tabela TIpada).

    Returns:
        list[dict]: Lista de tipadas existentes no banco de dados.
    """
    response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_fcs/buscar_tipadas", timeout=300)
    response = response.json()

    if response["status"] != "success":
        error_message = f"{response["status"]}: {response['message']}."
        logging.error(error_message)
        raise ValueError(error_message)
    else:
        return response["data"]


def buscar_variaveis():
    """
    Busca as variáveis presente no banco de dados (tabela Variavel).

    Returns:
        list[dict]: Lista de variáveis existentes no banco de dados.
    """
    response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_fcs/buscar_variaveis", timeout=300)
    response = response.json()

    if response["status"] != "success":
        error_message = f"{response["status"]}: {response['message']}."
        logging.error(error_message)
        raise ValueError(error_message)
    else:
        return response["data"]


def adicionar_chaves_tipologia(fcs_grats):
    """
    Adiciona as chaves "tipo_de_ocorrencia" e "descricao_rhnet" nas FCs e GRATs. O documento com as chaves pode ser encontrado em ...scripts/monitoramento_fcs/sistema_de_fcs/standalones/tipologias_fcs.py.

    Args:
        fcs_grats (list[dict]): Lista de FCs e GRATs à adicionar as chaves. Deve conter pelo menos o campo "cod_fc" no dicionário.

    Returns:
        list[dict]: Lista de dicionários com os campos "tipo_de_ocorrencia" e "descricao_rhnet" adicionados em cada FCs e GRATs.
    """
    global nao_encontradas

    for fcs in fcs_grats:
        try:
            fcs["tipo_de_ocorrencia"] = tipologias[int(fcs["cod_fc"])]["tipo_de_ocorrencia"]
            fcs["descricao_rhnet"] = tipologias[int(fcs["cod_fc"])]["descricao_rhnet"]
        except Exception as e:
            if isinstance(e, KeyError):
                # Se elas não forem encontradas no documento com as chaves adicionada na variável global
                nao_encontradas.append(int(fcs["cod_fc"]))
                continue
            else:
                logging.error(f"Erro inesperado na adição de chaves as FCs e GRATs. Erro: adicionar_chaves_tipologia, {e}")
                raise
    return fcs_grats


def atualizar_fcs_service(detalhadas_fcs, fcs_grats_existentes):
    """
    Atualiza a tabela Tipadas no banco de dados.

    Args:
        detalhadas_fcs (list[dict]) : Lista de FCs e GRATs (dados da tabela Tipada) a serem atualizadas. Deve conter pelo menos os campos "cod_fc", "simbolo", "tipo_de_ocorrencia", "descricao" e "obs" no dicionário.
        fcs_grats_existentes (list[dict]): Lista de FCS e GRATs (dados da tabela Tipada) existentes no banco de dados. Deve conter pelo menos os campos "id", "cod_fc", "simbolo", "tipo_deOcorrencia", "descricao" e "obs" no dicionário.

    Returns:
        dict: 
            Se sucesso: {"status": "success", "id_variavel": "id_variavel_atualizada", "data": "variavel"}\n
            Se erro: {"status": "resultado", "fc_missing": "cod_fc_atualizar_inexistente"}
    """
    # Usada para encontrar o Id correspondente daquela FCs e GRATs do banco de dados
    lookup_fc = (int(detalhadas_fcs["cod_fc"]), detalhadas_fcs["simbolo"], detalhadas_fcs["tipo_de_ocorrencia"], detalhadas_fcs["descricao"], detalhadas_fcs["obs"])

    # Loop para inserir as FCs e GRATs no banco de dados
    for k, v in fcs_grats_existentes.items():
        if v == lookup_fc:
            response = requests_session.post(f'{os.getenv("api_base_url")}/api/sistema_de_fcs/atualizar_tipada',
                        json={
                            "qtde_vagas": detalhadas_fcs["qtde_vagas"],
                            "valor_total": detalhadas_fcs["valor_total"],
                            "obs": detalhadas_fcs["obs"],
                            "status_inativa": detalhadas_fcs["status_inativa"],
                            "id": k
                        }, timeout=300)
            response = response.json()

            if response["status"] != "success":
                # Caso enviado dados insuficientes, ou campo em branco, ou None (com excessão do campo "obs") gera KeyError
                raise KeyError(response["message"])
            return {"status": "success", "id_tipada": k,"data": detalhadas_fcs}
    else:
        return {"status": "missing", "fc_missing": detalhadas_fcs}


def atualizar_variaveis_service(detalhadas_variaveis, variaveis_existentes):
    """
    Atualiza a tabela Variaveis no banco de dados.

    Args:
        detalhadas_variaveis (list[dict]) : Lista de variáveis (dados da tabela Variaveis) a serem atualizadas. Deve conter pelo menos os campos "id_tipada", "variacao" e "obs" no dicionário.
        variaveis_existentes (list[dict]): Lista de variáveis (dados da tabela Variaveis) existentes no banco de dados. Deve conter pelo menos os campos "id", "id_tipada", "variacao" e "obs" no dicionário.

    Returns:
        dict: 
            Se sucesso: {"status": "success", "id_variavel": "id_variavel_atualizada", "data": "variavel"}\n
            Se erro: {"status": "resultado", "fc_missing": "cod_fc_atualizar_inexistente"}
    """
    # Usada para encontrar o Id correspondente daquela variável do banco de dados
    lookup_variaveis = (detalhadas_variaveis["id_tipada"], detalhadas_variaveis["variacao"], detalhadas_variaveis["obs"])

    # Loop para inserir a variável no banco de dados
    for k, v in variaveis_existentes.items():
        if v == lookup_variaveis:
            response = requests_session.post(f'{os.getenv("api_base_url")}/api/sistema_de_fcs/atualizar_variavel',
                        json={
                            "valor_variavel": detalhadas_variaveis["valor_variavel"],
                            "id": k
                        }, timeout=300)
            response = response.json()

            if response["status"] != "success":
                # Caso enviado dados insuficientes, ou campo em branco, ou None gera KeyError
                raise KeyError(response["message"])
            return {"status": "success", "id_variavel": k, "data": variaveis_existentes}
    else:
        return {"status": "missing", "fc_missing": variaveis_existentes}


def inativar_fcs(fcs_inativas, fcs_grats_existentes):
    """
    Inativa as FCS e GRATs.

    Args:
        fcs_inativas (list): Lista de FCs e GRATs a serem inativadas. A lista deve ser o código das FCs e GRATs.
        fcs_grats_existentes (dict): Dicionário das FCs e GRATs existentes no banco de dados. O formato do dicionário deve ser {"id": (cod_fc, simbolo, tipo_ocorrencia, descricao, obs)}. Os nomes no dicionário de exemplo são os nomes das colunas da tabela Tipada.

    Returns:
        dict: 
            Se sucesso: {"status": "success", "id_tipada": "id_tipada_inativada", "data": "cod_fc_inativada"}\n
            Se erro: {"status": "resultado", "fc_missing": "cod_fc_inativar_inexistente"}
    """
    # Loop para inserir as FCs e GRATs no banco de dados
    for k, v in fcs_grats_existentes.items():
        if v[0] in fcs_inativas:
            response = requests_session.post(f'{os.getenv("api_base_url")}/api/sistema_de_fcs/inativar_tipada',
                        json={
                            "id": k
                        }, timeout=300)
            response = response.json()

            if response["status"] != "success":
                # Caso enviado dados insuficientes, ou campo em branco, ou None gera KeyError
                raise KeyError(response["message"])
            return {"status": "success", "id_tipada": k, "data": fcs_inativas}
    else:
        return {"status": "missing", "fc_missing": fcs_inativas}