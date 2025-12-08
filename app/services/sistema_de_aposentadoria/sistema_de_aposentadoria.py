# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import session

# Imports locais
from app.utils.sei_API_utils import *

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def calcular_carga_horaria_service(query):
    """Faz a requisição para a API calcular a carga horária com base no vínculo informado."""
    
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Referencia import Referencia
    
    # Busca as cargas horárias relacionadas ao vínculo informado
    cargas_horarias = CargaHorariaReferencia.query\
        .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)\
        .join(Referencia, Referencia.id == CargaHorariaReferencia.referencia_id)\
        .filter(Vinculo.vinculo == query)\
        .order_by(Referencia.ano.asc(), Referencia.mes.asc())\
        .all()
    anos = sorted(list(set([carga_horaria.referencia.ano for carga_horaria in cargas_horarias])))
    
    # TODO:  Regras de cálculo da carga horária
    
    
    # Formatação dos dados
    cargas_horarias_formatadas = {}
    for ano in anos:
        
        # Busca as cargas horárias do ano atual
        cargas_horarias_ano_atual = CargaHorariaReferencia.query\
            .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)\
            .join(Referencia, Referencia.id == CargaHorariaReferencia.referencia_id)\
            .filter(Vinculo.vinculo == query, Referencia.ano == ano)\
            .order_by(Referencia.ano.asc(), Referencia.mes.asc())\
            .all()

        # Cria um dicionário com os meses e valores correspondentes
        dados_meses = {c.referencia.mes: c.ch for c in cargas_horarias_ano_atual}

        # Gera uma lista completando com 0 os meses que não possuem dados
        lista_ano_completo = []
        for mes in range(1, 13):
            lista_ano_completo.append(dados_meses.get(mes, "-"))
        
        # Adiciona a lista formatada ao dicionário final
        cargas_horarias_formatadas[ano] = lista_ano_completo

    return cargas_horarias_formatadas, anos


def enviar_carga_horaria_sei_service(vinculo: str, cargas_horarias: list, processo: str):
    """
    Envia a carga horária para o SEI.
    """
    
    # Busca a template
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Cálculo_da_Média_de_Carga_Horária_Anual.html", "r", encoding="utf-8") as f:
        template = f.read()
        
    # Troca os placeholders do corpo do texto
    template = template.replace("@TABLE@", gerar_tabela(cargas_horarias))

    # Faz a requisição para incluir o cálculo da média da carga horária no SEI
    response = requisicao_incluir_calculo_media_carga_horaria(processo, template)
    json = response.json()
    
    return json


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
        
