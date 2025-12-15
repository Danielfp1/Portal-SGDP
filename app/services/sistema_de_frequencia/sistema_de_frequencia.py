# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import datetime

# Imports de terceiros

# Imports locais
from app.utils.sfr_utils import *
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.formatacoes_utils import formatar_cpf
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def executar_alteracoes_sfr() -> None:
    """
    Executa as alterações sugeridas no Sistema de Frequência (SFR).
    """

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_pendencias", json={"query": None, "status": "Pendente de execução", "per_page": 10000})
    json = response.json()
    pendencias = json.get("data", [])

    # Inicia o navegador
    driver = iniciar_chrome()
    if not realizar_login_portal_antigo(driver):
        return False
    acessar_sfr(driver, portal='Portal Antigo')

    # Executa as alterações
    for pendencia in pendencias:

        if os.getenv("DEBUG") == "True":

            # Realiza a ação conforme o tipo de pendência
            match pendencia["tipo"]:            
                    case "Inclusão":
                        resposta_do_sistema = incluir_service(driver, pendencia)
                    case "Exclusão":
                        resposta_do_sistema = excluir_service(driver, pendencia)
                    case "Alteração de carga horária":
                        resposta_do_sistema = alterar_carga_horaria_service(driver, pendencia)
                    case "Escala dos vigias":
                        resposta_do_sistema = alterar_escala_dos_vigias_service(driver, pendencia)
                    case _:
                        raise ValueError("Tipo de ajuste desconhecido.")
                    
            # Atualiza os dados do SFR
            acessar_sfr(driver, portal='Portal Antigo')
            dados_servidor = buscar_dados_sfr(driver, formatar_cpf(pendencia["servidor"]["cpf"]))
                
            # Atualiza a pendência na API
            response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/concluir_pendencia", json={"pendencia_id": pendencia['id'], "status": resposta_do_sistema, "dados_servidor": dados_servidor})

        else:

            while True:

                try:

                    # Realiza a ação conforme o tipo de pendência
                    match pendencia["tipo"]:            
                            case "Inclusão":
                                resposta_do_sistema = incluir_service(driver, pendencia)
                            case "Exclusão":
                                resposta_do_sistema = excluir_service(driver, pendencia)
                            case "Alteração de carga horária":
                                resposta_do_sistema = alterar_carga_horaria_service(driver, pendencia)
                            case "Escala dos vigias":
                                resposta_do_sistema = alterar_escala_dos_vigias_service(driver, pendencia)
                            case _:
                                raise ValueError("Tipo de ajuste desconhecido.")
                        
                    # Atualiza os dados do SFR
                    acessar_sfr(driver, portal='Portal Antigo')
                    dados_servidor = buscar_dados_sfr(driver, formatar_cpf(pendencia["servidor"]["cpf"]))
                        
                    # Atualiza a pendência na API
                    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/concluir_pendencia", json={"pendencia_id": pendencia['id'], "status": resposta_do_sistema, "dados_servidor": dados_servidor})
                    break

                except Exception as e:

                    if "org.hibernate" in str(e) or "no such alert" in str(e):
                        continue

                    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/concluir_pendencia", json={"pendencia_id": pendencia['id'], "status": "Erro", "observacao": str(e)[:500]})
                    break

    return True


def incluir_service(driver: webdriver, pendencia: dict) -> None:
    """
    Inclui um servidor no SFR.
    """

    try:
        # Extrai os dados
        cpf = pendencia["servidor"]["cpf"]
        regime = pendencia["dados"]["sugestao"]["regime"]
        tipo = pendencia["dados"]["sugestao"]["tipo"]
        situacao_funcional = pendencia["dados"]["sugestao"]["situacao_funcional"]
        data_de_inicio = datetime.strptime(pendencia["dados"]["sugestao"]["data_de_inicio"], "%Y-%m-%d").strftime("%d/%m/%Y")
        cargo = pendencia["dados"]["sugestao"]["cargo"]
        carga_horaria_diaria = pendencia["dados"]["sugestao"]["carga_horaria_diaria"]
        carga_horaria_semanal = pendencia["dados"]["sugestao"]["carga_horaria_semanal"]
        nivel_de_acesso = pendencia["dados"]["sugestao"]["nivel_de_acesso"]
        perfil_para_ocorrencia = pendencia["dados"]["sugestao"]["perfil_para_ocorrencia"]
        lotacao = pendencia["dados"]["sugestao"]["lotacao"].split('-')[0].strip()
        maquinas_de_ponto = pendencia["dados"]["sugestao"]["maquinas_de_ponto"].split(",")
        tabela_de_horarios = pendencia["dados"]["sugestao"]["tabela_de_horarios"]
        dispensa_de_ponto = pendencia["dados"]["sugestao"]["dispensa_de_ponto"]
        dispensa_de_ponto_atual = True if pendencia["dados_sfr_atual"] and pendencia["dados_sfr_atual"]["dispensa_de_ponto"] else False
    except:
        raise ValueError("Preencha todos os dados.")
    
    if (not maquinas_de_ponto or maquinas_de_ponto == ['']) and dispensa_de_ponto:
        raise ValueError("Selecione ao menos uma máquina de ponto.")

    # Inclui o servidor no SFR
    incluir(driver, cpf, regime, tipo, situacao_funcional, data_de_inicio, cargo, carga_horaria_diaria, carga_horaria_semanal, nivel_de_acesso, perfil_para_ocorrencia, lotacao, maquinas_de_ponto, tabela_de_horarios, dispensa_de_ponto)

    # Verifica se a dispensa de ponto foi alterada
    if dispensa_de_ponto != dispensa_de_ponto_atual:
        if dispensa_de_ponto:
            dispensar(driver, cpf, data_de_inicio)
        else:

            # Tenta remover a dispensa, mas ignora o erro caso já tenha sido removida
            try:
                remover_dispensa(driver, cpf, data_de_inicio)
            except Exception as e:
                if "Já possui" not in str(e):
                    raise e

    # Concede o acesso ao SFR
    gerenciar_acessos(driver, cpf, ["298"])

    return "Concluído"


def excluir_service(driver: webdriver, pendencia: dict) -> None:
    """
    Exclui um servidor do SFR.
    """

    # Extrai os dados
    cpf = pendencia["servidor"]["cpf"]
    try:
        data_de_termino = datetime.strptime(pendencia["dados"]["sugestao"]["data_de_termino"], "%Y-%m-%d").strftime("%d/%m/%Y")
    except:
        raise ValueError("Preencha todos os dados.")
    dispensa_de_ponto_atual = True if pendencia["dados_sfr_atual"]["dispensa_de_ponto"] else False

    # Verifica se possui dispensa de ponto ativa
    try:
        if dispensa_de_ponto_atual:
            remover_dispensa(driver, cpf, data_de_termino)
    except Exception as e:
        if "Já possui" not in str(e): # Verifica se já possui data de término na dispensa
            raise e

    # Inclui o servidor no SFR
    excluir(driver, cpf, data_de_termino, inativo_exception=False)

    return "Concluído"


def alterar_carga_horaria_service(driver: webdriver, pendencia: dict) -> None:
    """
    Altera a carga horária de um servidor no SFR.
    """

    # Extrai os dados
    cpf = pendencia["servidor"]["cpf"]
    carga_horaria_diaria = pendencia["dados"]["sugestao"]["carga_horaria_diaria"]
    carga_horaria_semanal = pendencia["dados"]["sugestao"]["carga_horaria_semanal"]
    tabela_de_horarios = pendencia["dados"]["sugestao"]["tabela_de_horarios"]
    data_de_inicio = datetime.strptime(pendencia["dados"]["sugestao"]["data_de_inicio"], "%Y-%m-%d").strftime("%d/%m/%Y")

    # Altera a carga horária do servidor no SFR
    alterar_carga_horaria(driver, cpf, carga_horaria_diaria, carga_horaria_semanal, tabela_de_horarios, data_de_inicio)

    return "Concluído"


def alterar_escala_dos_vigias_service(driver: webdriver, pendencia: dict) -> None:
    """
    Altera a escala dos vigias no SFR.
    """

    # Extrai os dados
    cpf = pendencia["servidor"]["cpf"]
    escala = pendencia["dados"]["sugestao"]["escala"]
    nome = pendencia["servidor"]["nome"]
    data_de_inicio = datetime.strptime(pendencia["dados"]["sugestao"]["data_de_inicio"], "%Y-%m-%d").strftime("%d/%m/%Y")

    # Altera a escala dos vigias no SFR
    if escala == "Remover":
        remover_escala_dos_vigias(driver, cpf, data_de_inicio)
    else:
        alterar_escala_dos_vigias(driver, cpf, nome, escala, data_de_inicio)

    return "Concluído"