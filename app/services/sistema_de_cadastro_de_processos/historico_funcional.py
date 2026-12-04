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


def _esc_html(val) -> str:
    """Escapa caracteres HTML básicos mantendo o texto limpo para o editor do SEI."""
    if val is None:
        return ""
    s = str(val)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _fmt_int_br(val) -> str:
    try:
        n = int(str(val).replace(".", "").replace(",", "").strip())
        if n == 0:
            return "-"
        return f"{n:,}".replace(",", ".")
    except Exception:
        s = str(val or "").strip()
        return s if s else "-"


def _fmt_num_2d(val, permitir_zero=False) -> str:
    try:
        n = int(str(val).strip())
        if n == 0 and not permitir_zero:
            return "-"
        return f"{n:02d}" if n < 10 else str(n)
    except Exception:
        s = str(val or "").strip()
        return s if s else "-"


def _limpar_caracteres_sei(html: str) -> str:
    """Converte pontuação tipográfica Unicode para entidades HTML seguras no editor/API do SEI."""
    if not html:
        return ""
    mapeamento = {
        "\u2014": "&mdash;",  # —
        "\u2013": "&ndash;",  # –
        "\u201c": "&ldquo;",  # “
        "\u201d": "&rdquo;",  # ”
        "\u2018": "&lsquo;",  # ‘
        "\u2019": "&rsquo;",  # ’
    }
    for ch, ent in mapeamento.items():
        html = html.replace(ch, ent)
    return html


def _secao_barra_sei(titulo: str, subtitulo: str = "") -> str:
    """Renderiza cabeçalho de seção institucional em tabela (100% compatível com SEI/PDF)."""
    sub_html = (
        f'<div style="font-family:Calibri, Arial, sans-serif; font-size:8.5pt; font-weight:normal; '
        f'color:#DCE6F2; margin-top:2px;">{subtitulo}</div>'
        if subtitulo else ""
    )
    return (
        '<table cellspacing="0" cellpadding="0" style="width:100%; border-collapse:collapse; margin:14px 0 6px 0;">'
        '<tbody><tr>'
        '<td style="background-color:#1B365D; color:#FFFFFF; font-family:Calibri, Arial, sans-serif; '
        'font-size:9.5pt; font-weight:bold; letter-spacing:0.4px; padding:5px 10px; '
        'border-left:5px solid #C5A059;">'
        f'{titulo}{sub_html}'
        '</td>'
        '</tr></tbody></table>'
    )


def gerar_secoes_historico_funcional_sei(dados: dict) -> dict:
    """
    Gera as seções HTML institucionais do documento SEI 'Histórico Funcional Aposentadoria'
    (IdSerie 14136, SEDUC/SUAP-06631):
      - enderecamento_assunto -> seção 'Endereçamento-assunto'
      - corpo_texto           -> seção 'Copo do texto 1' (até Data da Assinatura Eletrônica | Informante)
      - assinaturas           -> seção 'Nome e cargo/função do servidor'
    """
    modelo = (dados.get("modelo") or "prof_mulher").strip()
    is_transposicao_only = modelo == "transposicao"
    incluir_transposicao = is_transposicao_only or bool(dados.get("incluir_bloco_transposicao"))

    ident = dados.get("identificacao") or {}
    cargo_unico = _esc_html(ident.get("cargo_unico") or "-")
    vinculo_val = _esc_html(ident.get("vinculo") or "-")
    cpf_val = _esc_html(ident.get("cpf") or "-")

    # Paleta institucional SEDUC / SUAP (azul-marinho + dourado + cinzas suaves)
    tbl_style = (
        'width:100%; border-collapse:collapse; font-family:Calibri, Arial, sans-serif; '
        'font-size:9.5pt; color:#1A202C; margin-bottom:10px; border:1px solid #CBD5E0;'
    )
    th_c = (
        'border:1px solid #CBD5E0; border-bottom:2px solid #1B365D; background-color:#EDF2F7; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:center; '
        'font-weight:bold; font-size:8.5pt; letter-spacing:0.2px;'
    )
    th_l = (
        'border:1px solid #CBD5E0; border-bottom:2px solid #1B365D; background-color:#EDF2F7; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:left; '
        'font-weight:bold; font-size:8.5pt; letter-spacing:0.2px;'
    )
    td_lbl = (
        'border:1px solid #CBD5E0; background-color:#EDF2F7; color:#1B365D; '
        'padding:6px 10px; vertical-align:middle; font-weight:bold; font-size:8.5pt; letter-spacing:0.2px;'
    )
    td_b = 'border:1px solid #CBD5E0; padding:6px 8px; vertical-align:middle; color:#1A202C;'
    td_c = 'border:1px solid #CBD5E0; padding:6px 8px; vertical-align:middle; text-align:center; color:#1A202C;'
    td_tot_l = (
        'border:1px solid #CBD5E0; border-top:2px solid #1B365D; background-color:#E6EEF8; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; font-weight:bold;'
    )
    td_tot_c = (
        'border:1px solid #CBD5E0; border-top:2px solid #1B365D; background-color:#E6EEF8; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:center; font-weight:bold;'
    )

    def _bg_zebra(idx: int) -> str:
        return ' background-color:#F8FAFC;' if (idx % 2 == 1) else ' background-color:#FFFFFF;'

    partes = []

    # TÍTULO INSTITUCIONAL DO DOCUMENTO
    subtitulo_doc = (
        "Relatório de Transposição Funcional &ndash; Supervisão de Aposentadoria (SUAP / GEVAN)"
        if is_transposicao_only
        else "Supervisão de Aposentadoria (SUAP) &ndash; Gerência de Direitos e Vantagens (GEVAN)"
    )
    partes.append(f'''
    <table cellspacing="0" cellpadding="0" style="width:100%; border-collapse:collapse; margin-bottom:14px;">
        <tbody>
            <tr>
                <td style="text-align:center; padding:10px 12px 10px 12px; border-top:3px solid #1B365D; border-bottom:2px solid #C5A059; background-color:#F8FAFC;">
                    <div style="font-family:Calibri, Arial, sans-serif; font-size:12.5pt; font-weight:bold; color:#1B365D; letter-spacing:0.8px;">
                        HISTÓRICO FUNCIONAL PARA FINS DE APOSENTADORIA
                    </div>
                    <div style="font-family:Calibri, Arial, sans-serif; font-size:8.5pt; color:#4A5568; margin-top:3px;">
                        {subtitulo_doc}
                    </div>
                </td>
            </tr>
        </tbody>
    </table>
    ''')

    # I - IDENTIFICAÇÃO (sem 1º/2º Cargo; sempre VÍNCULO mesmo no modelo 2883)
    partes.append(_secao_barra_sei("I &ndash; IDENTIFICAÇÃO DO(A) SERVIDOR(A)"))
    partes.append(f'''
    <table cellspacing="0" cellpadding="6" style="{tbl_style}">
        <tbody>
            <tr>
                <td style="{td_lbl} width:18%;">CARGO:</td>
                <td colspan="3" style="{td_b} background-color:#FFFFFF; font-weight:bold; font-size:10pt; color:#1A202C;">{cargo_unico}</td>
            </tr>
            <tr>
                <td style="{td_lbl} width:18%;">VÍNCULO:</td>
                <td style="{td_c} width:32%; background-color:#F8FAFC; font-weight:bold;">{vinculo_val}</td>
                <td style="{td_lbl} width:14%;">CPF:</td>
                <td style="{td_c} width:36%; background-color:#F8FAFC; font-weight:bold;">{cpf_val}</td>
            </tr>
        </tbody>
    </table>
    ''')

    # II - EVOLUÇÃO DA SITUAÇÃO FUNCIONAL
    evolucao = dados.get("evolucao_funcional") or []
    rows_ev = []
    for idx, ev in enumerate(evolucao):
        cargo_txt = _esc_html(ev.get("cargo") or "")
        ref_txt = _esc_html(ev.get("ref_nivel") or "").strip()
        if ref_txt and ref_txt not in cargo_txt:
            cargo_txt = f"{cargo_txt} {ref_txt}".strip()
        ato_txt = _esc_html(ev.get("ato") or "-")
        regime_txt = _esc_html(ev.get("regime") or "Estatutário")
        data_txt = _esc_html(ev.get("data_partir") or "-")
        bg = _bg_zebra(idx)
        rows_ev.append(
            f'<tr>'
            f'<td style="{td_b}{bg} font-weight:bold; color:#1B365D;">{cargo_txt or "-"}</td>'
            f'<td style="{td_b}{bg}">{ato_txt}</td>'
            f'<td style="{td_c}{bg}">{regime_txt}</td>'
            f'<td style="{td_c}{bg} font-weight:bold;">{data_txt}</td>'
            f'</tr>'
        )
    if not rows_ev:
        rows_ev.append(f'<tr><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

    partes.append(_secao_barra_sei("II &ndash; EVOLUÇÃO DA SITUAÇÃO FUNCIONAL"))
    partes.append(f'''
    <table cellspacing="0" cellpadding="6" style="{tbl_style}">
        <thead>
            <tr>
                <th style="{th_l} width:32%;">CARGOS</th>
                <th style="{th_l} width:40%;">ATOS</th>
                <th style="{th_c} width:14%;">REGIME JURÍDICO</th>
                <th style="{th_c} width:14%;">A PARTIR</th>
            </tr>
        </thead>
        <tbody>{"".join(rows_ev)}</tbody>
    </table>
    ''')

    if not is_transposicao_only:
        # III - PERÍODO(S) CELETISTA(S)
        celetistas = dados.get("periodos_celetistas") or []
        rows_cl = []
        for idx, cl in enumerate(celetistas):
            bg = _bg_zebra(idx)
            rows_cl.append(
                f'<tr>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("orgao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("cargo") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("admissao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("demissao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("ctc") or "-")}</td>'
                f'</tr>'
            )
        if not rows_cl:
            rows_cl.append(f'<tr><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

        partes.append(_secao_barra_sei(
            "III &ndash; PERÍODO(S) CELETISTA(S) TRABALHADO(S) NO ESTADO DE GOIÁS COM FILIAÇÃO NO RGPS",
            "(Averbação automática, nos termos do Decreto nº 3.112/1999, artigo 10, § 2º)"
        ))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th style="{th_c} width:16%;">ÓRGÃO</th>
                    <th style="{th_c} width:20%;">CARGO / FUNÇÃO</th>
                    <th style="{th_c} width:24%;">ADMISSÃO / ENQUADRAMENTO / CELETISTA</th>
                    <th style="{th_c} width:20%;">DEMISSÃO / MUDANÇA REGIME</th>
                    <th style="{th_c} width:20%;">CTC / COMPREV</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_cl)}</tbody>
        </table>
        ''')

        # IV - AVERBAÇÃO DE TEMPO DE SERVIÇO
        averb_grupos = dados.get("averbacoes") or []
        averb_tot = dados.get("averbacoes_total") or {}
        rows_av = []
        if averb_grupos:
            for grp in averb_grupos:
                ato_av = _esc_html(grp.get("ato") or "-")
                rows_av.append(
                    f'<tr>'
                    f'<td style="{th_l} width:64%;">ATO ADMINISTRATIVO: <span style="font-weight:normal; color:#1A202C;">{ato_av}</span></td>'
                    f'<td style="{th_c} width:12%;">TOTAL EM DIAS</td>'
                    f'<td style="{th_c} width:8%;">ANOS</td>'
                    f'<td style="{th_c} width:8%;">MESES</td>'
                    f'<td style="{th_c} width:8%;">DIAS</td>'
                    f'</tr>'
                )
                itens_grp = grp.get("itens") or [grp]
                for idx, item in enumerate(itens_grp):
                    org = _esc_html(item.get("orgao") or "-")
                    fun = _esc_html(item.get("funcao") or "-")
                    per = _esc_html(item.get("periodo") or "-")
                    td_d = _fmt_int_br(item.get("total_dias"))
                    tem_dias = td_d != "-"
                    bg = _bg_zebra(idx)
                    rows_av.append(
                        f'<tr>'
                        f'<td style="{td_b}{bg} line-height:1.45;">'
                        f'<strong style="color:#1B365D;">Órgão:</strong> {org}<br>'
                        f'<strong style="color:#1B365D;">Função:</strong> {fun}<br>'
                        f'<strong style="color:#1B365D;">Período(s)/Efeitos:</strong> {per}'
                        f'</td>'
                        f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                        f'<td style="{td_c}{bg}">{_fmt_num_2d(item.get("anos"), permitir_zero=tem_dias) if tem_dias else "-"}</td>'
                        f'<td style="{td_c}{bg}">{str(int(item.get("meses") or 0)) if tem_dias else "-"}</td>'
                        f'<td style="{td_c}{bg}">{_fmt_num_2d(item.get("dias"), permitir_zero=tem_dias) if tem_dias else "-"}</td>'
                        f'</tr>'
                    )
        else:
            rows_av.append(
                f'<tr>'
                f'<td style="{th_l} width:64%;">ATO ADMINISTRATIVO</td>'
                f'<td style="{th_c} width:12%;">TOTAL EM DIAS</td>'
                f'<td style="{th_c} width:8%;">ANOS</td>'
                f'<td style="{th_c} width:8%;">MESES</td>'
                f'<td style="{th_c} width:8%;">DIAS</td>'
                f'</tr>'
                f'<tr>'
                f'<td style="{td_b} color:#718096;">Não constam períodos averbados.</td>'
                f'<td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td>'
                f'</tr>'
            )

        av_tot_d = _fmt_int_br(averb_tot.get("total_dias"))
        av_has = av_tot_d != "-"
        rows_av.append(
            f'<tr>'
            f'<td style="{td_tot_l}">TOTAL DE AVERBAÇÕES</td>'
            f'<td style="{td_tot_c}">{av_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(averb_tot.get("anos"), permitir_zero=av_has) if av_has else "-"}</td>'
            f'<td style="{td_tot_c}">{str(int(averb_tot.get("meses") or 0)) if av_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(averb_tot.get("dias"), permitir_zero=av_has) if av_has else "-"}</td>'
            f'</tr>'
        )

        partes.append(_secao_barra_sei("IV &ndash; AVERBAÇÃO DE TEMPO DE SERVIÇO"))
        partes.append(f'<table cellspacing="0" cellpadding="6" style="{tbl_style}"><tbody>{"".join(rows_av)}</tbody></table>')

        # V - LICENÇA-PRÊMIO NÃO GOZADA CONTADA EM DOBRO
        lps = dados.get("licencas_premio") or []
        lp_tot = dados.get("licencas_premio_total") or {}
        rows_lp = []
        for idx, lp in enumerate(lps):
            td_d = _fmt_int_br(lp.get("total_dias"))
            has_d = td_d != "-"
            bg = _bg_zebra(idx)
            rows_lp.append(
                f'<tr>'
                f'<td style="{td_b}{bg}">{_esc_html(lp.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                f'<td style="{td_c}{bg}">{_fmt_num_2d(lp.get("anos"), permitir_zero=has_d) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{str(int(lp.get("meses") or 0)) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_num_2d(lp.get("dias"), permitir_zero=has_d) if has_d else "-"}</td>'
                f'</tr>'
            )
        if not rows_lp:
            rows_lp.append(f'<tr><td style="{td_b} color:#718096;">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')
        lp_tot_d = _fmt_int_br(lp_tot.get("total_dias"))
        lp_has = lp_tot_d != "-"
        rows_lp.append(
            f'<tr>'
            f'<td style="{td_tot_l}">TOTAL</td>'
            f'<td style="{td_tot_c}">{lp_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(lp_tot.get("anos"), permitir_zero=lp_has) if lp_has else "-"}</td>'
            f'<td style="{td_tot_c}">{str(int(lp_tot.get("meses") or 0)) if lp_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(lp_tot.get("dias"), permitir_zero=lp_has) if lp_has else "-"}</td>'
            f'</tr>'
        )
        partes.append(_secao_barra_sei("V &ndash; LICENÇA-PRÊMIO NÃO GOZADA CONTADA EM DOBRO"))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th style="{th_l} width:64%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_lp)}</tbody>
        </table>
        ''')

        # VI - AFASTAMENTO
        afasts = dados.get("afastamentos") or []
        af_tot = dados.get("afastamentos_total") or {}
        rows_af = []
        for idx, af in enumerate(afasts):
            td_d = _fmt_int_br(af.get("total_dias"))
            has_d = td_d != "-"
            bg = _bg_zebra(idx)
            rows_af.append(
                f'<tr>'
                f'<td style="{td_b}{bg}">{_esc_html(af.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                f'<td style="{td_c}{bg}">{_fmt_num_2d(af.get("anos"), permitir_zero=has_d) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{str(int(af.get("meses") or 0)) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_num_2d(af.get("dias"), permitir_zero=has_d) if has_d else "-"}</td>'
                f'</tr>'
            )
        if not rows_af:
            rows_af.append(f'<tr><td style="{td_b} color:#718096;">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')
        af_tot_d = _fmt_int_br(af_tot.get("total_dias"))
        af_has = af_tot_d != "-"
        rows_af.append(
            f'<tr>'
            f'<td style="{td_tot_l}">TOTAL DE AFASTAMENTOS</td>'
            f'<td style="{td_tot_c}">{af_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(af_tot.get("anos"), permitir_zero=af_has) if af_has else "-"}</td>'
            f'<td style="{td_tot_c}">{str(int(af_tot.get("meses") or 0)) if af_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_num_2d(af_tot.get("dias"), permitir_zero=af_has) if af_has else "-"}</td>'
            f'</tr>'
        )
        partes.append(_secao_barra_sei("VI &ndash; AFASTAMENTO"))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th style="{th_l} width:64%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_af)}</tbody>
        </table>
        ''')

        # VII - DISPOSIÇÃO
        disps = dados.get("disposicoes") or []
        rows_dp = []
        for idx, dp in enumerate(disps):
            bg = _bg_zebra(idx)
            rows_dp.append(
                f'<tr>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("orgao_destino") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("com_onus") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("periodo") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{_fmt_int_br(dp.get("dias"))}</td>'
                f'</tr>'
            )
        if not rows_dp:
            rows_dp.append(f'<tr><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

        partes.append(_secao_barra_sei("VII &ndash; DISPOSIÇÃO"))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th style="{th_c} width:24%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:24%;">ÓRGÃO DE DESTINO</th>
                    <th style="{th_c} width:16%;">COM ÔNUS PARA ORIGEM</th>
                    <th style="{th_c} width:24%;">PERÍODO(S)</th>
                    <th style="{th_c} width:12%;">TEMPO (DIAS)</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_dp)}</tbody>
        </table>
        ''')

        # VIII - TEMPO DE SERVIÇO APURADO
        linhas_tempo = dados.get("tempo_apurado_linhas") or []
        rows_tp = []
        for idx, lt in enumerate(linhas_tempo):
            desc = _esc_html(lt.get("descricao") or "")
            is_bold = bool(lt.get("negrito"))
            td_d = _fmt_int_br(lt.get("total_dias"))
            has_d = td_d != "-"
            a_str = _fmt_num_2d(lt.get("anos"), permitir_zero=has_d) if has_d else "-"
            m_str = str(int(lt.get("meses") or 0)) if has_d else "-"
            d_str = _fmt_num_2d(lt.get("dias"), permitir_zero=has_d) if has_d else "-"
            if is_bold:
                rows_tp.append(
                    f'<tr>'
                    f'<td style="{td_tot_l}">{desc}</td>'
                    f'<td style="{td_tot_c}">{td_d}</td>'
                    f'<td style="{td_tot_c}">{a_str}</td>'
                    f'<td style="{td_tot_c}">{m_str}</td>'
                    f'<td style="{td_tot_c}">{d_str}</td>'
                    f'</tr>'
                )
            else:
                bg = _bg_zebra(idx)
                rows_tp.append(
                    f'<tr>'
                    f'<td style="{td_b}{bg}">{desc}</td>'
                    f'<td style="{td_c}{bg}">{td_d}</td>'
                    f'<td style="{td_c}{bg}">{a_str}</td>'
                    f'<td style="{td_c}{bg}">{m_str}</td>'
                    f'<td style="{td_c}{bg}">{d_str}</td>'
                    f'</tr>'
                )

        tipo_ex = dados.get("tipo_exercicio") or "servico_prestado"
        chk_mag = "X" if tipo_ex == "magisterio" else "&nbsp;&nbsp;"
        chk_srv = "X" if tipo_ex != "magisterio" else "&nbsp;&nbsp;"
        sty_mag = "font-weight:bold; color:#1B365D;" if tipo_ex == "magisterio" else "color:#4A5568;"
        sty_srv = "font-weight:bold; color:#1B365D;" if tipo_ex != "magisterio" else "color:#4A5568;"

        partes.append(_secao_barra_sei("VIII &ndash; TEMPO DE SERVIÇO APURADO"))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style} margin-bottom:6px;">
            <thead>
                <tr>
                    <th style="{th_l} width:64%;">TEMPO QUE INFLUENCIA NA APOSENTADORIA</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_tp)}</tbody>
        </table>
        <table cellspacing="0" cellpadding="6" style="width:100%; border-collapse:collapse; margin-bottom:10px; border:1px solid #CBD5E0; background-color:#F8FAFC;">
            <tbody>
                <tr>
                    <td style="border-left:4px solid #2C5282; padding:6px 10px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; line-height:1.5;">
                        <span style="{sty_mag}">(&nbsp;{chk_mag}&nbsp;) Em efetivo exercício em funções de magistério</span><br>
                        <span style="{sty_srv}">(&nbsp;{chk_srv}&nbsp;) De serviço prestado</span>
                    </td>
                </tr>
            </tbody>
        </table>
        ''')

        # IX - VANTAGENS A SEREM INCORPORADAS
        quinquenios = dados.get("quinquenios") or []
        rows_qq = []
        tot_perc = 0
        tot_10 = 0
        tot_5 = 0
        for idx, q in enumerate(quinquenios, start=1):
            lbl = _esc_html(q.get("label") or f"{idx}º Adicional")
            dt_q = _esc_html(q.get("data") or "-")
            try:
                p_num = int(str(q.get("percentual") or "0").replace("%", "").strip())
            except Exception:
                p_num = 0
            tot_perc += p_num
            q10 = "1" if p_num == 10 else "-"
            q5 = "1" if p_num == 5 else "-"
            if p_num == 10:
                tot_10 += 1
            elif p_num == 5:
                tot_5 += 1
            bg = _bg_zebra(idx - 1)
            rows_qq.append(
                f'<tr>'
                f'<td style="{td_c}{bg} font-weight:bold; color:#1B365D;">{lbl}</td>'
                f'<td style="{td_c}{bg}">{dt_q}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{f"{p_num}%" if p_num > 0 else "-"}</td>'
                f'<td style="{td_c}{bg}">{q10}</td>'
                f'<td style="{td_c}{bg}">{q5}</td>'
                f'</tr>'
            )
        rows_qq.append(
            f'<tr>'
            f'<td style="{td_tot_c}">TOTAL</td>'
            f'<td style="{td_tot_c}">&mdash;</td>'
            f'<td style="{td_tot_c}">{tot_perc}%</td>'
            f'<td style="{td_tot_c}">{tot_10 if tot_10 > 0 else "-"}</td>'
            f'<td style="{td_tot_c}">{tot_5 if tot_5 > 0 else "-"}</td>'
            f'</tr>'
        )
        partes.append(_secao_barra_sei("IX &ndash; VANTAGENS A SEREM INCORPORADAS"))
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th style="{th_c} width:22%;">GRATIFICAÇÃO ADICIONAL</th>
                    <th style="{th_c} width:28%;">DATA DE IMPLEMENTAÇÃO</th>
                    <th style="{th_c} width:22%;">VALOR DO ADICIONAL</th>
                    <th style="{th_c} width:14%;">QUANT. (10%)</th>
                    <th style="{th_c} width:14%;">QUANT. (5%)</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_qq)}</tbody>
        </table>
        ''')

        incentivo = dados.get("incentivo_funcional") or {}
        if incentivo.get("ativo") and (incentivo.get("texto") or "").strip():
            partes.append(
                f'<table cellspacing="0" cellpadding="8" style="width:100%; border-collapse:collapse; margin-bottom:10px; border:1px solid #CBD5E0; background-color:#F8FAFC;">'
                f'<tbody><tr><td style="border-left:4px solid #2C5282; padding:8px 12px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C; text-align:justify; line-height:1.45;">'
                f'{_esc_html(incentivo.get("texto"))}</td></tr></tbody></table>'
            )

        # X - OBSERVAÇÃO
        obs_paragrafos = [p.strip() for p in (dados.get("observacoes_blocos") or []) if p and p.strip()]
        obs_html = "".join(
            f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">{_esc_html(p).replace(chr(10), "<br>")}</p>'
            for p in obs_paragrafos
        ) or '<p style="margin:4px 0; color:#718096;">Sem observações adicionais.</p>'
        partes.append(_secao_barra_sei("X &ndash; OBSERVAÇÕES"))
        partes.append(
            f'<table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin-bottom:10px; border:1px solid #CBD5E0; background-color:#FFFFFF;">'
            f'<tbody><tr><td style="border-left:4px solid #1B365D; padding:10px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{obs_html}</td></tr></tbody></table>'
        )

        # XI - FUNDAMENTAÇÃO LEGAL DA APOSENTADORIA REQUERIDA
        fundamentacao = (dados.get("fundamentacao_legal") or "").strip()
        fund_html = "".join(
            f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">{_esc_html(l)}</p>'
            for l in fundamentacao.splitlines() if l.strip()
        ) or '<p style="margin:4px 0; color:#718096;">-</p>'
        partes.append(_secao_barra_sei("XI &ndash; FUNDAMENTAÇÃO LEGAL DA APOSENTADORIA REQUERIDA"))
        partes.append(
            f'<table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin-bottom:10px; border:1px solid #CBD5E0; background-color:#F8FAFC;">'
            f'<tbody><tr><td style="border-left:4px solid #C5A059; padding:10px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{fund_html}</td></tr></tbody></table>'
        )

    # BLOCO DE TRANSPOSIÇÃO (Modelo 2883 ou opcional Adm)
    if incluir_transposicao:
        tr_cfg = dados.get("transposicao") or {}
        tr_texto = (tr_cfg.get("texto") or "").strip()
        if not is_transposicao_only:
            partes.append(_secao_barra_sei("QUADRO DE TRANSPOSIÇÃO FUNCIONAL (AAE)"))
        if tr_texto:
            tr_pars = "".join(
                f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">'
                f'{_esc_html(par.strip()).replace(chr(10), "<br>")}</p>'
                for par in tr_texto.split("\n\n") if par.strip()
            )
            partes.append(
                f'<table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin-bottom:8px; border:1px solid #CBD5E0; background-color:#FFFFFF;">'
                f'<tbody><tr><td style="border-left:4px solid #2C5282; padding:8px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{tr_pars}</td></tr></tbody></table>'
            )
        partes.append(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead>
                <tr>
                    <th colspan="2" style="{th_c}">LEI Nº 11.865/92</th>
                    <th colspan="2" style="{th_c}">LEI Nº 13.910/01</th>
                    <th colspan="2" style="{th_c}">LEI Nº 14.940/04</th>
                </tr>
                <tr>
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Símbolo</th>
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Nível</th>
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Quadro</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_11865_cargo") or "ASG")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_11865_simbolo") or "A-2")}</td>
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_13910_cargo") or "AAE")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_13910_nivel") or "I")}</td>
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_14940_cargo") or "AAE")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_14940_quadro") or "Apoio")}</td>
                </tr>
            </tbody>
        </table>
        ''')

    # RODAPÉ: DATA ASSINATURA + INFORMANTE
    informante = _esc_html(dados.get("informante") or "")
    partes.append(f'''
    <table cellspacing="0" cellpadding="7" style="width:100%; border-collapse:collapse; margin-top:14px; margin-bottom:12px; border:1px solid #CBD5E0; background-color:#F8FAFC; font-family:Calibri, Arial, sans-serif; font-size:9.5pt;">
        <tbody>
            <tr>
                <td style="border-right:1px solid #CBD5E0; padding:7px 10px; width:38%; color:#4A5568;">
                    <strong style="color:#1B365D;">Data:</strong> Data da Assinatura Eletrônica.
                </td>
                <td style="padding:7px 10px; width:62%; color:#1A202C;">
                    <strong style="color:#1B365D;">Informante:</strong> {informante}
                </td>
            </tr>
        </tbody>
    </table>
    ''')

    # BLOCO DE ASSINATURAS (vai para a seção "Nome e cargo/função do servidor")
    assinaturas = dados.get("assinaturas") or []
    html_assinaturas = ""
    if assinaturas and not is_transposicao_only:
        ass_rows = []
        for ass in assinaturas:
            nome_a = _esc_html(ass.get("nome") or "").strip()
            cargo_a = _esc_html(ass.get("cargo") or "").strip()
            if nome_a:
                ass_rows.append(
                    '<tr><td style="text-align:center; padding:18px 10px 4px 10px;">'
                    '<div style="width:270px; margin:0 auto 5px auto; border-top:1px solid #A0AEC0;"></div>'
                    f'<div style="font-family:Calibri, Arial, sans-serif; font-size:10pt; font-weight:bold; color:#1B365D;">{nome_a}</div>'
                    f'<div style="font-family:Calibri, Arial, sans-serif; font-size:9pt; font-style:italic; color:#4A5568;">{cargo_a}</div>'
                    '</td></tr>'
                )
        if ass_rows:
            html_assinaturas = (
                '<table cellspacing="0" cellpadding="0" style="width:100%; border-collapse:collapse; margin-top:6px;">'
                f'<tbody>{"".join(ass_rows)}</tbody></table>'
            )

    return {
        "enderecamento_assunto": '<p class="Texto_Alinhado_Esquerda"><strong>Assunto: Histórico Funcional Aposentadoria</strong></p>',
        "corpo_texto": _limpar_caracteres_sei("".join(partes)),
        "assinaturas": _limpar_caracteres_sei(html_assinaturas),
    }


def gerar_html_historico_funcional_sei(dados: dict) -> str:
    """Retorna o HTML completo (corpo + assinaturas) para a janela de pré-visualização."""
    secoes = gerar_secoes_historico_funcional_sei(dados)
    return secoes["corpo_texto"] + secoes["assinaturas"]


# ==============================================================================
# CONFIGURAÇÃO FIXA DA API SEI PARA HISTÓRICO FUNCIONAL APOSENTADORIA
# (seguindo o padrão de app/services/sistema_de_cadastro_de_processos/criar_documento.py)
# ==============================================================================
SEI_API_INCLUIR_DOCUMENTO_URL = "https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento"
SEI_UNIDADE_SUAP = "06631"
SEI_ID_SERIE_HISTORICO_FUNCIONAL = "14136"


def enviar_historico_funcional_sei_service(processo: str, nome_servidor: str, dados: dict, id_unidade: str = SEI_UNIDADE_SUAP):
    """
    Gera o HTML institucional do Histórico Funcional Aposentadoria e envia para o SEI
    via API (https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento),
    respeitando exatamente as seções da série 14136.
    """
    secoes = gerar_secoes_historico_funcional_sei(dados)
    limpar = lambda s: (s or "").replace("\n", "").replace("\r", "").replace("\t", "").strip()

    assunto_limpo = limpar(secoes["enderecamento_assunto"])
    corpo_limpo = limpar(secoes["corpo_texto"])
    assinaturas_limpo = limpar(secoes["assinaturas"])
    html_preview = secoes["corpo_texto"] + secoes["assinaturas"]

    payload = {
        "IdUnidade": SEI_UNIDADE_SUAP,
        "Documento": {
            "IdProcedimento": str(processo),
            "Tipo": "G",
            "IdSerie": SEI_ID_SERIE_HISTORICO_FUNCIONAL,
            "Descricao": "Histórico Funcional Aposentadoria",
            "NivelAcesso": "0",
            "Interessados": [{"Nome": nome_servidor}] if nome_servidor else [],
            "ConteudoSecoes": [
                {"Nome": "Endereçamento-assunto", "Conteudo": assunto_limpo},
                {"Nome": "Copo do texto 1", "Conteudo": corpo_limpo},
                {"Nome": "Data do Documento", "Conteudo": ""},
                {"Nome": "Nome e cargo/função do servidor", "Conteudo": assinaturas_limpo},
                {"Nome": "Rodapé", "Conteudo": ""},
            ],
        },
    }

    resp = requests_session.post(
        SEI_API_INCLUIR_DOCUMENTO_URL,
        json=payload,
        timeout=30,
    )
    if resp.status_code != 200:
        return {"status": "error", "message": f"Erro API SEI ({resp.status_code}): {resp.text}"}, resp.status_code

    data_resp = resp.json() if resp.content else {}
    if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
        documento_gerado = data_resp.get("DocumentoFormatado")
        if not documento_gerado and isinstance(data_resp.get("data"), dict):
            documento_gerado = data_resp["data"].get("DocumentoFormatado")
        msg = (
            f"Histórico Funcional ({documento_gerado}) gerado no SEI com sucesso!"
            if documento_gerado
            else "Histórico Funcional gerado no SEI com sucesso!"
        )
        return {"status": "success", "message": msg, "documento": documento_gerado, "sei": data_resp, "html": html_preview}, 200

    return {
        "status": "error",
        "message": data_resp.get("message") or "Erro desconhecido ao criar documento no SEI.",
        "sei": data_resp,
    }, 400