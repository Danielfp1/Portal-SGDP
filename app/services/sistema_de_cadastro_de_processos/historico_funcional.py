# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os

# Imports de terceiros
from flask import session

# Imports locais
from app.utils.sei_API_utils import *
from app.config.requests import requests_session


################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

classe_mapping = {
    "Professor - I": "PROFESSOR, CLASSE I",
    "Professor - II": "PROFESSOR, CLASSE II",
    "Professor - III": "PROFESSOR, CLASSE III",
    "Professor - IV": "PROFESSOR, CLASSE IV",
}

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################


def calcular_carga_horaria_service(vinculo: str):
    """Faz a requisição para a API calcular a carga horária com base no vínculo informado."""
    
    # Busca os dados na API
    # Nota: Se vinculo for ID (int), converte para string ou ajusta conforme API espera
    response = requests_session.post(url=f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/calcular_carga_horaria", json={"vinculo": vinculo})
    json_resp = response.json()
        
    # Verifica por erros na requisição
    if json_resp.get("status") == "error":
        logging.error(f"Erro ao calcular carga horária: {json_resp.get('traceback')}")
        return None, None, None, json_resp.get("message")
    
    # Formata a carga horária com dois dígitos decimais
    for ano in json_resp['cargas_horarias']:
        json_resp['cargas_horarias'][ano] = [f"{ch:.2f}" if isinstance(ch, (int, float)) else ch for ch in json_resp['cargas_horarias'][ano]]
        
    # Salva os dados na sessão
    session['cargas_horarias'] = json_resp['cargas_horarias']
    session['anos'] = json_resp['anos']
    session['vinculo'] = json_resp['vinculo']
    session['letra'] = json_resp['letra']
    
    # Retorna os resultados
    return json_resp['cargas_horarias'], json_resp['anos'], json_resp['vinculo'], None


def enviar_media_carga_horaria_sei_service(cargas_horarias: list, processo: str, id_unidade: int):
    """
    Envia a carga horária para o SEI.
    """
    
    # Busca a template
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Cálculo_da_Média_de_Carga_Horária_Anual.html", "r", encoding="utf-8") as f:
        template = f.read()
        
    # Troca os placeholders do corpo do texto
    template = template.replace("@TABLE@", gerar_tabela(cargas_horarias))
    template = template.replace("@NOME@", session["vinculo"]["servidor"]["nome"])
    template = template.replace("@CARGO@", classe_mapping.get(session["vinculo"]["cargo"]["descricao"], session["vinculo"]["cargo"]["descricao"]))
    template = template.replace("@LETRA@", session["letra"])
    
    # Limpeza para evitar erro de JSON
    template_limpo = template.replace('\n', '').replace('\r', '').replace('\t', '')

    # Payload
    json_resp = {
            "IdUnidade": id_unidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 5840,
                "Descricao": "Documento inserido via API",
                "NivelAcesso": "1",
                "IdHipoteseLegal": "19",
                "ConteudoSecoes": [
                    {"Nome": "Corpo do Texto", "Conteudo": template_limpo},
                    {"Nome": "Data do documento", "Conteudo": ""},
                    {"Nome": 'Rodapé', 'Conteudo': ""}
                ]
            }
        }
    
    return json_resp


def gerar_tabela(cargas_horarias: list):
    """
    Gera a tabela de cargas horárias em formato HTML.
    """
    
    # Gera o cabeçalho da tabela
    html = """
<table border="1" cellpadding="1" cellspacing="1" style="height:4px;margin-left:auto;margin-right:auto;width:90%;">
	<tbody>
		<tr>
			<td style="width: 158px;">
			<p class="Texto_Centralizado"><strong>ANOS</strong></p>
			</td>
			<td style="width: 96px;">
			<p class="Tabela_Texto_Centralizado"><strong>JAN</strong></p>
			</td>
			<td style="width: 83px;">
			<p class="Tabela_Texto_Centralizado"><strong>FEV</strong></p>
			</td>
			<td style="width: 85px;">
			<p class="Tabela_Texto_Centralizado"><strong>MAR</strong></p>
			</td>
			<td style="width: 80px;">
			<p class="Tabela_Texto_Centralizado"><strong>ABR</strong></p>
			</td>
			<td style="width: 79px;">
			<p class="Tabela_Texto_Centralizado"><strong>MAI</strong></p>
			</td>
			<td style="width: 76px;">
			<p class="Tabela_Texto_Centralizado"><strong>JUN</strong></p>
			</td>
			<td style="width: 77px;">
			<p class="Tabela_Texto_Centralizado"><strong>JUL</strong></p>
			</td>
			<td style="width: 77px;">
			<p class="Tabela_Texto_Centralizado"><strong>AGO</strong></p>
			</td>
			<td style="width: 77px;">
			<p class="Tabela_Texto_Centralizado"><strong>SET</strong></p>
			</td>
			<td style="width: 78px;">
			<p class="Tabela_Texto_Centralizado"><strong>OUT</strong></p>
			</td>
			<td style="width: 77px;">
			<p class="Tabela_Texto_Centralizado"><strong>NOV</strong></p>
			</td>
			<td style="width: 78px;">
			<p class="Tabela_Texto_Centralizado">&nbsp;</p>

			<p class="Tabela_Texto_Centralizado"><strong>DEZ</strong></p>

			<p class="Tabela_Texto_Centralizado">&nbsp;</p>
			</td>
		</tr>
    """
    
    # Preenche as linhas da tabela
    for carga_horaria in cargas_horarias:
        html += f"""
		<tr>
			<td>
			<p class="Tabela_Texto_Centralizado">&nbsp;</p>

			<p class="Tabela_Texto_Centralizado"><strong>{carga_horaria['ano']}</strong></p>

			<p class="Tabela_Texto_Centralizado">&nbsp;</p>
			</td>
        """
        
        # Preenche os valores do ano atual
        for ch in carga_horaria['meses']:
            html += f"""
			<td>
			<p class="Tabela_Texto_Centralizado">{ch}</p>
			</td>
            """
            
        html += """
		</tr>
        """
        
    # Fecha a tabela
    html += """
    </tbody>
</table>
    """
        
    return html
        

def enviar_planilha_de_calculo_sei_service(processo: str, id_unidade: int):
    """
    Envia a planilha de cálculo para o SEI.
    """
    
    # Busca a template
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Media-Carga-Horaria-Aposentadoria.html", "r", encoding="utf-8") as f:
        template = f.read()
        
    # Troca os placeholders do corpo do texto
    template = template.replace("@nome_servidor@", session["vinculo"]["servidor"]["nome"])
    template = template.replace("@cargo@", f'{classe_mapping.get(session["vinculo"]["cargo"]["descricao"], session["vinculo"]["cargo"]["descricao"])}, NÍVEL "{session["letra"]}"')
    template = template.replace("@LETRA@", session["letra"])
    
    # Limpeza para evitar erro de JSON
    template_limpo = template.replace('\n', '').replace('\r', '').replace('\t', '')

    # Faz a requisição usando a função genérica e o ID da unidade dinâmico
    response = requisicao_incluir_documento_generico_sei(
        id_unidade, # <--- CORRIGIDO: Usa a unidade do usuário, não 6631 fixo
        processo, 
        346, 
        [{"Nome": 'Corpo do Texto', 'Conteudo': template_limpo}]
    )
    json_resp = response.json()
    
    return json_resp


def enviar_termo_de_ciencia_sei_service(processo: str, id_unidade: int):
    """
    Envia o termo de ciência para o SEI.
    """
    
    # Busca a template
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Termo-de-Ciencia_Carga-Horaria-Aposentadoria.html", "r", encoding="utf-8") as f:
        template = f.read()
        
    # Troca os placeholders do corpo do texto
    template = template.replace("@PROCESSO@", processo)
    template = template.replace("@SERVIDOR@", session["vinculo"]["servidor"]["nome"])
    template = template.replace("@CPF_SERVIDOR@", session["vinculo"]["servidor"]["cpf"])

    # Limpeza para evitar erro de JSON
    template_limpo = template.replace('\n', '').replace('\r', '').replace('\t', '')

    # Faz a requisição usando a função genérica e o ID da unidade dinâmico
    response = requisicao_incluir_documento_generico_sei(
        id_unidade, # <--- CORRIGIDO: Usa a unidade do usuário, não 6631 fixo
        processo, 
        785, 
        [{"Nome": 'Corpo do Texto', 'Conteudo': template_limpo}, {"Nome": 'Data', 'Conteudo': ''}]
    )
    json_resp = response.json()
    
    return json_resp