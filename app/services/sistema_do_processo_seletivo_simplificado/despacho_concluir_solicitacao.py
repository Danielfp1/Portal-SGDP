# Imports padrão
import os

# Imports de terceiros

# Imports locais
from app.config.requests import requests_session
from app.utils.sei_API_utils import requisicao_incluir_despacho

def concluir_solicitacao_service(mdl, nome, inscricao, processo, regional):
    """
    Faz a inclusão do despacho no SEI via API
    """
    
    # Busca o número de inscrição no banco
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_inscricao", json={"solicitacao_id": inscricao})
    data = response.json()
    
    # Verifica se a requisição foi bem sucedida
    if data["status"] == "error":
        return {"status": "error", "message": data['message']}
    
    # Retira "CRE-" da variavel regional
    regional = str(regional).replace("CRE-", "")
    
    # Busca o arquivo HTML do assunto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\assunto_Conclusao_cre-PSS.html", "r", encoding="utf-8") as f:
        # Define o assunto
        assunto = f.read()
    
    # Busca o HTML do Corpo do texto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Conclusao_cre-PSS.html", "r", encoding="utf-8") as f:
        # Define o assunto
        corpo_texto = f.read()
    
    # Troca os placeholders do corpo do texto
    corpoTextoProcessado = corpo_texto.replace("@nome@", nome)
    corpoTextoProcessado = corpoTextoProcessado.replace("@regional@", regional)
    corpoTextoProcessado = corpoTextoProcessado.replace("@inscricao@", data['data']['inscricao'])
    
    # Faz a requisição pra API do SEI
    response_incluir = requisicao_incluir_despacho(mdl, processo, nome, assunto, corpoTextoProcessado, "", "Concessão inserida via API")
    
    # Guarda a resposta da API do SEI
    response_incluir_data = response_incluir.json()
        
    # Pegando o status da resposta
    status_incluir = response_incluir_data.get("status", "").lower()

    # Verifico se o status é de sucesso
    if not status_incluir in ["success", "sucesso"]:
        return {"status": "error", "message": "Não foi possível incluir o documento"}, 500
    
    return {"status": "success", "message": "Documento criado com sucesso!"}, 200
    
