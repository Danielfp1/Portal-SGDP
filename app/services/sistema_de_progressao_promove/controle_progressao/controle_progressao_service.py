import os
import logging
from pathlib import Path

from app.config.db import db
from ....config.requests import requests_session
from app.models.sistema_de_progressao_promove.Progressao import Progressao
from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
from app.models.sistema_de_progressao_promove.Acelerador import Acelerador



def buscar_lista_solicitados_service(servidor_cpf: str = "", servidor_vinculo: str = ""):
    try:
        if not servidor_cpf and not servidor_vinculo:
            ...

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_detalhes_servidor",
                                        json={
                                            "servidor_cpf": servidor_cpf,
                                            "servidor_vinculo": servidor_vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de detalhes do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}
    else:
        return response
    
def buscar_progressoes_solicitadas(query: str, status: str, page: int):
    """
    Busca as solicitações cadastradas na regional do usuário
    """

    try:
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_progressoes_solicitadas?query={query}&status={status}&page={page}')

        data = response.json()

        return data
    except Exception as e:
        return {"message": f"Não foi possivel carregar as progressões. Problema no service - {str(e)}", "status": "error"}
    
def editar_aperfeicoamentos_service(id_progressao: int, tipos: list, modalidades: list, carga_horarias: list, instituicoes: list, acoes_educacionais: list, datas_conclusao: list, anexos: list, nome: str):
    """
    Função utilizada para fazer a edição dos aperfeicoamentos cadastradas na simulação
    """
    try:
        # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
        aperfeicoamentos = []
        caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\APERFEICOAMENTOS\{nome}"

        for i in range(0, len(anexos)):
            # Verifica se está vindo algum arquivo para ser salvo
            if anexos[i].filename:
                # Veririca se a pasta existe e cria caso necessário
                pasta = Path(caminho)
                pasta.mkdir(parents=True, exist_ok=True)
                
                # cria o nome do arquivo
                arquivo = f"{acoes_educacionais[i]}-{i}{Path(anexos[i].filename).suffix}"
                
                # Cria uma cópia na pasta do servidor
                anexos[i].save(rf"{caminho}\{arquivo}")

            aperfeicoamentos.append({
                "tipo": tipos[i],
                "modalidade": modalidades[i],
                "carga_horaria": carga_horarias[i],
                "instituicao": instituicoes[i],
                "acao_educacional": acoes_educacionais[i],
                "data_conclusao": datas_conclusao[i],
                "anexo": arquivo if anexos[i].filename else ""
            })

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_aperfeicoamentos', headers={"Content-Type": "application/json"}, json={
            "id_progressao": id_progressao,
            "aperfeicoamentos": aperfeicoamentos
        })
        
        # Busca a resposta da API
        data = response.json()

        return data
    
    except Exception as e:
        
        return {"message": f"Não foi possível editar os titulos. Problema no service - {str(e)}", "status": "error"}

def editar_titulos_service(id_progressao: int, tipos: list, nomes_titulos: list, carga_horarias: list, instituicoes: list, areas_de_conhecimento: list, relacoes_com_atribuicoes: list, usados: list, datas_conclusao: list, anexos: list, nome: str):
    """
    Função utilizada para fazer a edição dos titulos cadastradas na solicitação
    """
    # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
    titulos = []
    caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\TITULOS\{nome}"

    for i in range(0, len(anexos)):
        # Verifica se está vindo algum arquivo para ser salvo
        if anexos[i].filename:
            # Veririca se a pasta existe e cria caso necessário
            pasta = Path(caminho)
            pasta.mkdir(parents=True, exist_ok=True)
            
            # cria o nome do arquivo
            arquivo = f"{nomes_titulos[i]}-{i}{Path(anexos[i].filename).suffix}"
            
            # Cria uma cópia na pasta do servidor
            anexos[i].save(rf"{caminho}\{arquivo}")

        titulos.append({
            "tipo": tipos[i],
            "nome_titulo": nomes_titulos[i],
            "instituicao": instituicoes[i],
            "carga_horaria": carga_horarias[i],
            "area_de_conhecimento": areas_de_conhecimento[i],
            "relacao_com_atribuicao": relacoes_com_atribuicoes[i],
            "usado": usados[i],
            "data_conclusao": datas_conclusao[i],
            "anexo": arquivo if anexos[i].filename else ""
        })

    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_titulos', headers={"Content-Type": "application/json"}, json={
        "id_progressao": id_progressao,
        "titulos": titulos
    })
    
    # Busca a resposta da API
    data = response.json()

    return data