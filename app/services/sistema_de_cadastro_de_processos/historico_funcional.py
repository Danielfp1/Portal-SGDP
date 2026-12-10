# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import re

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
    evento_gerado = _extrair_documento_formatado_sei(json_resp)
    if evento_gerado:
        registrar_log_documento_aposentadoria(
            processo=processo,
            evento=evento_gerado,
            documento_gerado="Planilha de Cálculo",
            conteudo_documento=template_limpo,
            link_acesso=_extrair_link_acesso_sei(json_resp),
        )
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
    evento_gerado = _extrair_documento_formatado_sei(json_resp)
    if evento_gerado:
        registrar_log_documento_aposentadoria(
            processo=processo,
            evento=evento_gerado,
            documento_gerado="Termo de Ciência",
            conteudo_documento=template_limpo,
            link_acesso=_extrair_link_acesso_sei(json_resp),
        )
    return json_resp


_RE_TAG_SIMPLES_SEI = re.compile(r"&lt;(/?)(b|strong|i|em|u|s)&gt;", re.IGNORECASE)
_RE_TAG_BR_SEI = re.compile(r"&lt;br\s*/?&gt;", re.IGNORECASE)
_RE_TAG_SPAN_FECHAR_SEI = re.compile(r"&lt;/span&gt;", re.IGNORECASE)
_RE_TAG_SPAN_ABRIR_SEI = re.compile(r"&lt;span\s+style=&quot;((?:(?!&quot;).){1,200})&quot;&gt;", re.IGNORECASE)
_RE_CSS_SEGURO_SEI = re.compile(
    r"^(?:"
    r"color\s*:\s*(?:#[0-9a-fA-F]{3,6}|red|black|blue|green|rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\))"
    r"|background-color\s*:\s*(?:#[0-9a-fA-F]{3,6}|yellow|transparent|rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\))"
    r"|text-decoration\s*:\s*(?:underline|line-through|none)"
    r"|font-weight\s*:\s*(?:bold|normal|700|400)"
    r"|font-style\s*:\s*(?:italic|normal)"
    r")$",
    re.IGNORECASE,
)


def _restaurar_span_seguro_sei(match) -> str:
    style_raw = match.group(1)
    decls = [d.strip() for d in style_raw.split(";") if d.strip()]
    if not decls:
        return match.group(0)
    decls_validas = []
    for d in decls:
        if not _RE_CSS_SEGURO_SEI.match(d):
            return match.group(0)
        decls_validas.append(d)
    return f'<span style="{"; ".join(decls_validas)};">'


def _esc_html(val) -> str:
    """Escapa caracteres HTML básicos preservando apenas formatação inline segura do editor SEI
    (cor de texto/vermelho, marca-texto, negrito, itálico, sublinhado, tachado e quebra de linha)."""
    if val is None:
        return ""
    s = str(val)
    esc = (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    if "&lt;" not in esc:
        return esc
    esc = _RE_TAG_SIMPLES_SEI.sub(lambda m: f"<{m.group(1)}{m.group(2).lower()}>", esc)
    esc = _RE_TAG_BR_SEI.sub("<br>", esc)
    esc = _RE_TAG_SPAN_ABRIR_SEI.sub(_restaurar_span_seguro_sei, esc)
    esc = _RE_TAG_SPAN_FECHAR_SEI.sub("</span>", esc)
    # Garante fechamento de <span> caso algum trecho tenha sido cortado por quebra de linha
    abertos = len(re.findall(r"<span\b", esc, re.IGNORECASE))
    fechados = len(re.findall(r"</span\s*>", esc, re.IGNORECASE))
    if abertos > fechados:
        esc += "</span>" * (abertos - fechados)
    return esc


def _fmt_int_br(val) -> str:
    try:
        n = int(str(val).replace(".", "").replace(",", "").strip())
        if n == 0:
            return "-"
        return f"{n:,}".replace(",", ".")
    except Exception:
        s = str(val or "").strip()
        return s if s else "-"


def _fmt_tempo_num(val) -> str:
    """Formata Anos/Meses/Dias sem zero à esquerda (ex.: '2', não '02'); retorna '-' quando 0 ou vazio."""
    try:
        n = int(str(val).strip())
        return str(n) if n != 0 else "-"
    except Exception:
        s = str(val or "").strip()
        if not s or s in ("0", "00", "-"):
            return "-"
        return s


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


def _secao_tr_sei(titulo: str, colspan: int, subtitulo: str = "") -> str:
    """Renderiza a faixa de título institucional dentro do <thead> da própria tabela,
    evitando que o título fique órfão no fim da página tanto no Chrome Print quanto no wkhtmltopdf (SEI)."""
    sub_html = (
        f'<div style="font-family:Calibri, Arial, sans-serif; font-size:8.5pt; font-weight:normal; '
        f'color:#DCE6F2; margin-top:2px;">{subtitulo}</div>'
        if subtitulo else ""
    )
    return (
        '<tr style="page-break-inside:avoid; break-inside:avoid; page-break-after:avoid; break-after:avoid;">'
        f'<th colspan="{colspan}" style="background-color:#1B365D; color:#FFFFFF; text-align:left; '
        'font-family:Calibri, Arial, sans-serif; font-size:9.5pt; font-weight:bold; letter-spacing:0.4px; '
        'padding:6px 10px; border:2px solid #1B365D; border-left:5px solid #C5A059; '
        '-webkit-print-color-adjust:exact; print-color-adjust:exact;">'
        f'{titulo}{sub_html}'
        '</th>'
        '</tr>'
    )


def _bloco_secao_sei(conteudo_html: str, evitar_quebra: bool = True, margin_top: int = 12) -> str:
    """Agrupa uma seção para que título + tabela permaneçam juntos na mesma página."""
    brk = "page-break-inside:avoid; break-inside:avoid; " if evitar_quebra else ""
    return f'<div style="{brk}margin:{margin_top}px 0 0 0;">{conteudo_html}</div>'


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
    vinculo_label_txt = _esc_html((ident.get("vinculo_label") or "Vínculo").strip().rstrip(":")).upper()
    vinculo_val = _esc_html(ident.get("vinculo") or "-")
    cpf_val = _esc_html(ident.get("cpf") or "-")

    # Paleta institucional SEDUC / SUAP (azul-marinho + dourado + bordas reforçadas para impressão)
    print_exact = '-webkit-print-color-adjust:exact; print-color-adjust:exact;'
    thead_style = 'display:table-header-group; page-break-after:avoid; break-after:avoid;'
    tr_keep = 'page-break-inside:avoid; break-inside:avoid;'
    tbl_style = (
        'width:100%; border-collapse:collapse; font-family:Calibri, Arial, sans-serif; '
        'font-size:9.5pt; color:#1A202C; margin:0; border:2px solid #1B365D;'
    )
    th_c = (
        'border:1.5px solid #4A5568; border-bottom:2px solid #1B365D; background-color:#EDF2F7; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:center; '
        f'font-weight:bold; font-size:8.5pt; letter-spacing:0.2px; {print_exact}'
    )
    th_l = (
        'border:1.5px solid #4A5568; border-bottom:2px solid #1B365D; background-color:#EDF2F7; '
        'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:left; '
        f'font-weight:bold; font-size:8.5pt; letter-spacing:0.2px; {print_exact}'
    )
    td_lbl = (
        'border:1.5px solid #4A5568; background-color:#EDF2F7; color:#1B365D; '
        f'padding:6px 10px; vertical-align:middle; font-weight:bold; font-size:8.5pt; letter-spacing:0.2px; {print_exact}'
    )
    td_b = 'border:1.5px solid #4A5568; padding:6px 8px; vertical-align:middle; color:#1A202C;'
    td_c = 'border:1.5px solid #4A5568; padding:6px 8px; vertical-align:middle; text-align:center; color:#1A202C;'
    td_tot_l = (
        'border:1.5px solid #4A5568; border-top:2px solid #1B365D; background-color:#E6EEF8; '
        f'color:#1B365D; padding:6px 8px; vertical-align:middle; font-weight:bold; {print_exact}'
    )
    td_tot_c = (
        'border:1.5px solid #4A5568; border-top:2px solid #1B365D; background-color:#E6EEF8; '
        f'color:#1B365D; padding:6px 8px; vertical-align:middle; text-align:center; font-weight:bold; {print_exact}'
    )

    def _bg_zebra(idx: int) -> str:
        return ' background-color:#F8FAFC;' if (idx % 2 == 1) else ' background-color:#FFFFFF;'

    partes = []

    # I - IDENTIFICAÇÃO (sem 1º/2º Cargo; sempre VÍNCULO mesmo no modelo 2883)
    partes.append(_bloco_secao_sei(f'''
    <table cellspacing="0" cellpadding="6" style="{tbl_style}">
        <thead style="{thead_style}">
            {_secao_tr_sei("I &ndash; IDENTIFICAÇÃO DO(A) SERVIDOR(A)", 4)}
        </thead>
        <tbody>
            <tr style="{tr_keep}">
                <td style="{td_lbl} width:18%;">CARGO:</td>
                <td colspan="3" style="{td_b} background-color:#FFFFFF; font-weight:bold; font-size:10pt; color:#1A202C;">{cargo_unico}</td>
            </tr>
            <tr style="{tr_keep}">
                <td style="{td_lbl} width:18%;">{vinculo_label_txt}:</td>
                <td style="{td_c} width:32%; background-color:#F8FAFC; font-weight:bold;">{vinculo_val}</td>
                <td style="{td_lbl} width:14%;">CPF:</td>
                <td style="{td_c} width:36%; background-color:#F8FAFC; font-weight:bold;">{cpf_val}</td>
            </tr>
        </tbody>
    </table>
    ''', evitar_quebra=True, margin_top=4))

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
            f'<tr style="{tr_keep}">'
            f'<td style="{td_b} text-align:left !important;{bg} font-weight:bold; color:#1B365D;">{cargo_txt or "-"}</td>'
            f'<td style="{td_b} text-align:left !important;{bg}">{ato_txt}</td>'
            f'<td style="{td_c}{bg}">{regime_txt}</td>'
            f'<td style="{td_c}{bg} font-weight:bold;">{data_txt}</td>'
            f'</tr>'
        )
    if not rows_ev:
        rows_ev.append(f'<tr style="{tr_keep}"><td style="{td_b} text-align:left !important;">-</td><td style="{td_b} text-align:left !important;">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

    partes.append(_bloco_secao_sei(f'''
    <table cellspacing="0" cellpadding="6" style="{tbl_style}">
        <thead style="{thead_style}">
            {_secao_tr_sei("II &ndash; EVOLUÇÃO DA SITUAÇÃO FUNCIONAL", 4)}
            <tr style="{tr_keep}">
                <th style="{th_l} width:32%;">CARGOS</th>
                <th style="{th_l} width:40%;">ATOS</th>
                <th style="{th_c} width:14%;">REGIME JURÍDICO</th>
                <th style="{th_c} width:14%;">A PARTIR</th>
            </tr>
        </thead>
        <tbody>{"".join(rows_ev)}</tbody>
    </table>
    ''', evitar_quebra=(len(rows_ev) <= 12)))

    if not is_transposicao_only:
        # III - PERÍODO(S) CELETISTA(S)
        celetistas = dados.get("periodos_celetistas") or []
        rows_cl = []
        for idx, cl in enumerate(celetistas):
            bg = _bg_zebra(idx)
            rows_cl.append(
                f'<tr style="{tr_keep}">'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("orgao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("cargo") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("admissao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("demissao") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(cl.get("ctc") or "-")}</td>'
                f'</tr>'
            )
        if not rows_cl:
            rows_cl.append(f'<tr style="{tr_keep}"><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei(
                    "III &ndash; PERÍODO(S) CELETISTA(S) TRABALHADO(S) NO ESTADO DE GOIÁS COM FILIAÇÃO NO RGPS",
                    5,
                    "(Averbação automática, nos termos do Decreto nº 3.112/1999, artigo 10, § 2º)"
                )}
                <tr style="{tr_keep}">
                    <th style="{th_c} width:16%;">ÓRGÃO</th>
                    <th style="{th_c} width:20%;">CARGO / FUNÇÃO</th>
                    <th style="{th_c} width:24%;">ADMISSÃO / ENQUADRAMENTO / CELETISTA</th>
                    <th style="{th_c} width:20%;">DEMISSÃO / MUDANÇA REGIME</th>
                    <th style="{th_c} width:20%;">CTC / COMPREV</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_cl)}</tbody>
        </table>
        ''', evitar_quebra=(len(rows_cl) <= 8)))

        # IV - AVERBAÇÃO DE TEMPO DE SERVIÇO
        averb_grupos = dados.get("averbacoes") or []
        averb_tot = dados.get("averbacoes_total") or {}
        rows_av = []
        if averb_grupos:
            for grp in averb_grupos:
                ato_av = _esc_html(grp.get("ato") or "-")
                rows_av.append(
                    f'<tr style="{tr_keep} page-break-after:avoid; break-after:avoid;">'
                    f'<td style="{th_l} width:64%;">Ato Administrativo: <span style="font-weight:normal; color:#1A202C;">{ato_av}</span></td>'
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
                        f'<tr style="{tr_keep}">'
                        f'<td style="{td_b}{bg} line-height:1.45;">'
                        f'<strong style="color:#1B365D;">Órgão:</strong> {org}<br>'
                        f'<strong style="color:#1B365D;">Função:</strong> {fun}<br>'
                        f'<strong style="color:#1B365D;">Período(s)/Efeitos:</strong> {per}'
                        f'</td>'
                        f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                        f'<td style="{td_c}{bg}">{_fmt_tempo_num(item.get("anos")) if tem_dias else "-"}</td>'
                        f'<td style="{td_c}{bg}">{_fmt_tempo_num(item.get("meses")) if tem_dias else "-"}</td>'
                        f'<td style="{td_c}{bg}">{_fmt_tempo_num(item.get("dias")) if tem_dias else "-"}</td>'
                        f'</tr>'
                    )
        else:
            rows_av.append(
                f'<tr style="{tr_keep} page-break-after:avoid; break-after:avoid;">'
                f'<td style="{th_l} width:64%;">Ato Administrativo: -</td>'
                f'<td style="{th_c} width:12%;">TOTAL EM DIAS</td>'
                f'<td style="{th_c} width:8%;">ANOS</td>'
                f'<td style="{th_c} width:8%;">MESES</td>'
                f'<td style="{th_c} width:8%;">DIAS</td>'
                f'</tr>'
                f'<tr style="{tr_keep}">'
                f'<td style="{td_b} color:#718096;">Não constam períodos averbados.</td>'
                f'<td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td>'
                f'</tr>'
            )

        av_tot_d = _fmt_int_br(averb_tot.get("total_dias"))
        av_has = av_tot_d != "-"
        rows_av.append(
            f'<tr style="{tr_keep}">'
            f'<td style="{td_tot_l}">TOTAL</td>'
            f'<td style="{td_tot_c}">{av_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(averb_tot.get("anos")) if av_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(averb_tot.get("meses")) if av_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(averb_tot.get("dias")) if av_has else "-"}</td>'
            f'</tr>'
        )

        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei("IV &ndash; AVERBAÇÃO DE TEMPO DE SERVIÇO", 5)}
            </thead>
            <tbody>{"".join(rows_av)}</tbody>
        </table>
        ''', evitar_quebra=(len(rows_av) <= 10)))

        # V - LICENÇA-PRÊMIO NÃO GOZADA CONTADA EM DOBRO
        lps = dados.get("licencas_premio") or []
        lp_tot = dados.get("licencas_premio_total") or {}
        rows_lp = []
        for idx, lp in enumerate(lps):
            td_d = _fmt_int_br(lp.get("total_dias"))
            has_d = td_d != "-"
            bg = _bg_zebra(idx)
            rows_lp.append(
                f'<tr style="{tr_keep}">'
                f'<td style="{td_b}{bg}">{_esc_html(lp.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(lp.get("anos")) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(lp.get("meses")) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(lp.get("dias")) if has_d else "-"}</td>'
                f'</tr>'
            )
        if not rows_lp:
            rows_lp.append(f'<tr style="{tr_keep}"><td style="{td_b} color:#718096;">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')
        lp_tot_d = _fmt_int_br(lp_tot.get("total_dias"))
        lp_has = lp_tot_d != "-"
        rows_lp.append(
            f'<tr style="{tr_keep}">'
            f'<td style="{td_tot_l}">TOTAL</td>'
            f'<td style="{td_tot_c}">{lp_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(lp_tot.get("anos")) if lp_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(lp_tot.get("meses")) if lp_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(lp_tot.get("dias")) if lp_has else "-"}</td>'
            f'</tr>'
        )
        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei("V &ndash; LICENÇA-PRÊMIO NÃO GOZADA CONTADA EM DOBRO", 5)}
                <tr style="{tr_keep}">
                    <th style="{th_l} width:64%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_lp)}</tbody>
        </table>
        ''', evitar_quebra=(len(rows_lp) <= 8)))

        # VI - AFASTAMENTO
        afasts = dados.get("afastamentos") or []
        af_tot = dados.get("afastamentos_total") or {}
        rows_af = []
        for idx, af in enumerate(afasts):
            td_d = _fmt_int_br(af.get("total_dias"))
            has_d = td_d != "-"
            bg = _bg_zebra(idx)
            rows_af.append(
                f'<tr style="{tr_keep}">'
                f'<td style="{td_b} text-align:left !important;{bg}">{_esc_html(af.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{td_d}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(af.get("anos")) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(af.get("meses")) if has_d else "-"}</td>'
                f'<td style="{td_c}{bg}">{_fmt_tempo_num(af.get("dias")) if has_d else "-"}</td>'
                f'</tr>'
            )
        if not rows_af:
            rows_af.append(f'<tr style="{tr_keep}"><td style="{td_b} text-align:left !important; color:#718096;">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')
        af_tot_d = _fmt_int_br(af_tot.get("total_dias"))
        af_has = af_tot_d != "-"
        rows_af.append(
            f'<tr style="{tr_keep}">'
            f'<td style="{td_tot_l} text-align:left !important;">TOTAL</td>'
            f'<td style="{td_tot_c}">{af_tot_d}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(af_tot.get("anos")) if af_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(af_tot.get("meses")) if af_has else "-"}</td>'
            f'<td style="{td_tot_c}">{_fmt_tempo_num(af_tot.get("dias")) if af_has else "-"}</td>'
            f'</tr>'
        )
        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei("VI &ndash; AFASTAMENTO", 5)}
                <tr style="{tr_keep}">
                    <th style="{th_l} width:64%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_af)}</tbody>
        </table>
        ''', evitar_quebra=(len(rows_af) <= 8)))

        # VII - DISPOSIÇÃO
        disps = dados.get("disposicoes") or []
        rows_dp = []
        for idx, dp in enumerate(disps):
            bg = _bg_zebra(idx)
            rows_dp.append(
                f'<tr style="{tr_keep}">'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("ato") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("orgao_destino") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("com_onus") or "-")}</td>'
                f'<td style="{td_c}{bg}">{_esc_html(dp.get("periodo") or "-")}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{_fmt_int_br(dp.get("dias"))}</td>'
                f'</tr>'
            )
        if not rows_dp:
            rows_dp.append(f'<tr style="{tr_keep}"><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td><td style="{td_c}">-</td></tr>')

        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei("VII &ndash; DISPOSIÇÃO", 5)}
                <tr style="{tr_keep}">
                    <th style="{th_c} width:24%;">ATO ADMINISTRATIVO</th>
                    <th style="{th_c} width:24%;">ÓRGÃO DE DESTINO</th>
                    <th style="{th_c} width:16%;">COM ÔNUS PARA ORIGEM</th>
                    <th style="{th_c} width:24%;">PERÍODO(S)</th>
                    <th style="{th_c} width:12%;">TEMPO (DIAS)</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_dp)}</tbody>
        </table>
        ''', evitar_quebra=(len(rows_dp) <= 8)))

        # VIII - TEMPO DE SERVIÇO APURADO
        linhas_tempo = dados.get("tempo_apurado_linhas") or []
        rows_tp = []
        for idx, lt in enumerate(linhas_tempo):
            desc = _esc_html(lt.get("descricao") or "")
            is_bold = bool(lt.get("negrito"))
            td_d = _fmt_int_br(lt.get("total_dias"))
            has_d = td_d != "-"
            a_str = _fmt_tempo_num(lt.get("anos")) if has_d else "-"
            m_str = _fmt_tempo_num(lt.get("meses")) if has_d else "-"
            d_str = _fmt_tempo_num(lt.get("dias")) if has_d else "-"
            if is_bold:
                rows_tp.append(
                    f'<tr style="{tr_keep}">'
                    f'<td style="{td_tot_l} text-align:left !important;">{desc}</td>'
                    f'<td style="{td_tot_c}">{td_d}</td>'
                    f'<td style="{td_tot_c}">{a_str}</td>'
                    f'<td style="{td_tot_c}">{m_str}</td>'
                    f'<td style="{td_tot_c}">{d_str}</td>'
                    f'</tr>'
                )
            else:
                bg = _bg_zebra(idx)
                rows_tp.append(
                    f'<tr style="{tr_keep}">'
                    f'<td style="{td_b} text-align:left !important;{bg}">{desc}</td>'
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

        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style} margin-bottom:6px;">
            <thead style="{thead_style}">
                {_secao_tr_sei("VIII &ndash; TEMPO DE SERVIÇO APURADO", 5)}
                <tr style="{tr_keep}">
                    <th style="{th_l} width:64%;">TEMPO QUE INFLUENCIA NA APOSENTADORIA</th>
                    <th style="{th_c} width:12%;">TOTAL EM DIAS</th>
                    <th style="{th_c} width:8%;">ANOS</th>
                    <th style="{th_c} width:8%;">MESES</th>
                    <th style="{th_c} width:8%;">DIAS</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_tp)}</tbody>
        </table>
        <table cellspacing="0" cellpadding="6" style="width:100%; border-collapse:collapse; margin:0; border:1.5px solid #4A5568; background-color:#F8FAFC; {tr_keep}">
            <tbody>
                <tr style="{tr_keep}">
                    <td style="border-left:4px solid #2C5282; padding:6px 10px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; line-height:1.5;">
                        <span style="{sty_mag}">(&nbsp;{chk_mag}&nbsp;) Em efetivo exercício em funções de magistério</span><br>
                        <span style="{sty_srv}">(&nbsp;{chk_srv}&nbsp;) De serviço prestado</span>
                    </td>
                </tr>
            </tbody>
        </table>
        ''', evitar_quebra=(len(rows_tp) <= 12)))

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
                f'<tr style="{tr_keep}">'
                f'<td style="{td_c}{bg} font-weight:bold; color:#1B365D;">{lbl}</td>'
                f'<td style="{td_c}{bg}">{dt_q}</td>'
                f'<td style="{td_c}{bg} font-weight:bold;">{f"{p_num}%" if p_num > 0 else "-"}</td>'
                f'<td style="{td_c}{bg}">{q10}</td>'
                f'<td style="{td_c}{bg}">{q5}</td>'
                f'</tr>'
            )
        rows_qq.append(
            f'<tr style="{tr_keep}">'
            f'<td style="{td_tot_c}">TOTAL</td>'
            f'<td style="{td_tot_c}">&mdash;</td>'
            f'<td style="{td_tot_c}">{tot_perc}%</td>'
            f'<td style="{td_tot_c}">{tot_10 if tot_10 > 0 else "-"}</td>'
            f'<td style="{td_tot_c}">{tot_5 if tot_5 > 0 else "-"}</td>'
            f'</tr>'
        )
        blocos_grat_ix = []
        for chave_grat in ("incentivo_funcional", "formacao_avancada", "capacitacao"):
            grat_obj = dados.get(chave_grat) or {}
            if grat_obj.get("ativo") and (grat_obj.get("texto") or "").strip():
                blocos_grat_ix.append(
                    f'<table cellspacing="0" cellpadding="8" style="width:100%; border-collapse:collapse; margin-top:6px; border:1.5px solid #4A5568; background-color:#F8FAFC; {tr_keep}">'
                    f'<tbody><tr style="{tr_keep}"><td style="border-left:4px solid #2C5282; padding:8px 12px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C; text-align:justify; line-height:1.45;">'
                    f'{_esc_html(grat_obj.get("texto"))}</td></tr></tbody></table>'
                )
        inc_html = "".join(blocos_grat_ix)
        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {_secao_tr_sei("IX &ndash; VANTAGENS A SEREM INCORPORADAS", 5)}
                <tr style="{tr_keep}">
                    <th style="{th_c} width:22%;">GRATIFICAÇÃO ADICIONAL</th>
                    <th style="{th_c} width:28%;">DATA DE IMPLEMENTAÇÃO</th>
                    <th style="{th_c} width:22%;">VALOR DO ADICIONAL</th>
                    <th style="{th_c} width:14%;">QUANT. (10%)</th>
                    <th style="{th_c} width:14%;">QUANT. (5%)</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_qq)}</tbody>
        </table>
        {inc_html}
        ''', evitar_quebra=(len(rows_qq) <= 10)))

        # X - OBSERVAÇÃO
        obs_paragrafos = [p.strip() for p in (dados.get("observacoes_blocos") or []) if p and p.strip()]
        obs_html = "".join(
            f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">{_esc_html(p).replace(chr(10), "<br>")}</p>'
            for p in obs_paragrafos
        ) or '<p style="margin:4px 0; color:#718096;">Sem observações adicionais.</p>'
        obs_compacta = (len(obs_paragrafos) <= 6 and sum(len(p) for p in obs_paragrafos) <= 2200)
        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin:0; border:1.5px solid #4A5568; background-color:#FFFFFF;">
            <thead style="{thead_style}">
                {_secao_tr_sei("X &ndash; OBSERVAÇÕES", 1)}
            </thead>
            <tbody>
                <tr style="{tr_keep}">
                    <td style="border-left:4px solid #1B365D; padding:10px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{obs_html}</td>
                </tr>
            </tbody>
        </table>
        ''', evitar_quebra=obs_compacta))

        # XI - FUNDAMENTAÇÃO LEGAL DA APOSENTADORIA REQUERIDA
        fundamentacao = (dados.get("fundamentacao_legal") or "").strip()
        fund_html = "".join(
            f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">{_esc_html(l)}</p>'
            for l in fundamentacao.splitlines() if l.strip()
        ) or '<p style="margin:4px 0; color:#718096;">-</p>'
        partes.append(_bloco_secao_sei(f'''
        <table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin:0; border:1.5px solid #4A5568; background-color:#F8FAFC;">
            <thead style="{thead_style}">
                {_secao_tr_sei("XI &ndash; FUNDAMENTAÇÃO LEGAL DA APOSENTADORIA REQUERIDA", 1)}
            </thead>
            <tbody>
                <tr style="{tr_keep}">
                    <td style="border-left:4px solid #C5A059; padding:10px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{fund_html}</td>
                </tr>
            </tbody>
        </table>
        ''', evitar_quebra=True))

    # BLOCO DE TRANSPOSIÇÃO (Modelo 2883 ou opcional Adm)
    if incluir_transposicao:
        tr_cfg = dados.get("transposicao") or {}
        tr_texto = (tr_cfg.get("texto") or "").strip()
        tr_texto_html = ""
        if tr_texto:
            tr_pars = "".join(
                f'<p style="text-align:justify; text-indent:2.5em; margin:5px 0; line-height:1.48;">'
                f'{_esc_html(par.strip()).replace(chr(10), "<br>")}</p>'
                for par in tr_texto.split("\n\n") if par.strip()
            )
            tr_texto_html = (
                f'<table cellspacing="0" cellpadding="10" style="width:100%; border-collapse:collapse; margin-bottom:6px; border:1.5px solid #4A5568; background-color:#FFFFFF;">'
                + (f'<thead style="{thead_style}">{_secao_tr_sei("QUADRO DE TRANSPOSIÇÃO FUNCIONAL (AAE)", 1)}</thead>' if not is_transposicao_only else '')
                + f'<tbody><tr style="{tr_keep}"><td style="border-left:4px solid #2C5282; padding:8px 14px; font-family:Calibri, Arial, sans-serif; font-size:9.5pt; color:#1A202C;">{tr_pars}</td></tr></tbody></table>'
            )
        tr_title_in_tbl = (
            _secao_tr_sei("QUADRO DE TRANSPOSIÇÃO FUNCIONAL (AAE)", 6)
            if (not is_transposicao_only and not tr_texto) else ""
        )
        partes.append(_bloco_secao_sei(f'''
        {tr_texto_html}
        <table cellspacing="0" cellpadding="6" style="{tbl_style}">
            <thead style="{thead_style}">
                {tr_title_in_tbl}
                <tr style="{tr_keep}">
                    <th colspan="2" style="{th_c}">LEI Nº 11.865/92</th>
                    <th colspan="2" style="{th_c}">LEI Nº 13.910/01</th>
                    <th colspan="2" style="{th_c}">LEI Nº 14.940/04</th>
                </tr>
                <tr style="{tr_keep}">
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Símbolo</th>
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Nível</th>
                    <th style="{th_c}">Cargo</th><th style="{th_c}">Quadro</th>
                </tr>
            </thead>
            <tbody>
                <tr style="{tr_keep}">
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_11865_cargo") or "ASG")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_11865_simbolo") or "A-2")}</td>
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_13910_cargo") or "AAE")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_13910_nivel") or "I")}</td>
                    <td style="{td_c} font-weight:bold;">{_esc_html(tr_cfg.get("lei_14940_cargo") or "AAE")}</td>
                    <td style="{td_c}">{_esc_html(tr_cfg.get("lei_14940_quadro") or "Apoio")}</td>
                </tr>
            </tbody>
        </table>
        ''', evitar_quebra=True))

    # RODAPÉ: DATA ASSINATURA + INFORMANTE
    informante = _esc_html(dados.get("informante") or "")
    partes.append(_bloco_secao_sei(f'''
    <table cellspacing="0" cellpadding="7" style="width:100%; border-collapse:collapse; margin:0; border:1.5px solid #4A5568; background-color:#F8FAFC; font-family:Calibri, Arial, sans-serif; font-size:9.5pt;">
        <tbody>
            <tr style="{tr_keep}">
                <td style="border-right:1.5px solid #4A5568; padding:7px 10px; width:38%; color:#4A5568;">
                    <strong style="color:#1B365D;">Data:</strong> Data da Assinatura Eletrônica.
                </td>
                <td style="padding:7px 10px; width:62%; color:#1A202C;">
                    <strong style="color:#1B365D;">Informante:</strong> {informante}
                </td>
            </tr>
        </tbody>
    </table>
    ''', evitar_quebra=True, margin_top=14))

    # BLOCO DE ASSINATURAS (vai para a seção "Nome e cargo/função do servidor")
    assinaturas = dados.get("assinaturas") or []
    html_assinaturas = ""
    if assinaturas and not is_transposicao_only:
        ass_rows = []
        for ass in assinaturas:
            nome_a = _esc_html(ass.get("nome") or "").strip()
            cargo_a = _esc_html(ass.get("cargo") or "").strip()
            if nome_a:
                cargo_html = (
                    f'<br><span style="font-size:9.5pt; font-weight:normal; font-style:normal; color:#1A202C;">{cargo_a}</span>'
                    if cargo_a else ''
                )
                ass_rows.append(
                    '<p style="text-align:center; font-family:Calibri, Arial, sans-serif; font-size:10pt; '
                    'font-weight:normal; font-style:normal; color:#1A202C; margin:18px 0 8px 0; line-height:1.35;">'
                    f'{nome_a}{cargo_html}'
                    '</p>'
                )
        if ass_rows:
            html_assinaturas = "".join(ass_rows)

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
SEI_API_BASE_PROD = "https://sgdp.educacao.go.gov.br"
SEI_API_INCLUIR_DOCUMENTO_URL = f"{SEI_API_BASE_PROD}/api/sei_api/incluir_documento"
SEI_UNIDADE_SUAP = "06631"
SEI_ID_SERIE_HISTORICO_FUNCIONAL = "14136"
STATUS_LOG_APOSENTADORIA = "Sistema de Aposentadoria"


def _extrair_documento_formatado_sei(payload) -> str:
    """Extrai DocumentoFormatado de respostas da API SEI em diferentes níveis."""
    if not isinstance(payload, dict):
        return ""
    doc = payload.get("DocumentoFormatado")
    if doc:
        return str(doc).strip()
    data_sub = payload.get("data")
    if isinstance(data_sub, dict) and data_sub.get("DocumentoFormatado"):
        return str(data_sub.get("DocumentoFormatado")).strip()
    return ""


def registrar_log_documento_aposentadoria(
    processo: str,
    evento: str,
    documento_gerado: str,
    conteudo_documento="",
    link_acesso: str = "",
    bloco_interno: str = "",
    bloco_assinatura: str = "",
    unidade: str = SEI_UNIDADE_SUAP,
    status: str = STATUS_LOG_APOSENTADORIA,
) -> bool:
    """
    Registra o log do documento SEI gerado no Sistema de Aposentadoria via API
    (/api/sistema_de_cadastro_de_processos/registrar_log_documento_suap),
    seguindo o padrão dos módulos SUAP e GEAADS.
    """
    api_base_url = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not api_base_url or not processo or not evento:
        return False

    try:
        servidor_sessao = session.get("servidor") or {}
        usuario_sessao = session.get("usuario") or {}
        servidor_id = servidor_sessao.get("id")
        usuario_id = usuario_sessao.get("id") or servidor_id
    except RuntimeError:
        servidor_id = None
        usuario_id = None

    unidade_str = str(unidade or SEI_UNIDADE_SUAP)
    payload_log = {
        "servidor_id": servidor_id,
        "usuario_id": usuario_id,
        "process_number": str(processo),
        "processo": str(processo),
        "evento": str(evento),
        "idUnidade": unidade_str,
        "unidade": unidade_str,
        "documento_gerado": str(documento_gerado),
        "conteudo_documento": conteudo_documento if conteudo_documento is not None else "",
        "status": status,
        "link_acesso": link_acesso or "",
        "bloco_interno": str(bloco_interno or ""),
        "bloco_assinatura": str(bloco_assinatura or ""),
    }

    url_log = f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_log_documento_suap"
    try:
        resp = requests_session.post(url_log, json=payload_log, timeout=15)
        if resp.ok:
            return True
        logging.error(
            f"Falha ao registrar log do documento '{documento_gerado}' ({evento}) em {url_log}: "
            f"HTTP {resp.status_code} - {resp.text}"
        )
        return False
    except Exception as e:
        logging.error(f"Erro ao registrar log do documento '{documento_gerado}' ({evento}): {e}")
        return False


def _extrair_link_acesso_sei(payload) -> str:
    """Extrai o LinkAcesso (URL do SEI) de respostas da API SEI/SGDP em diferentes formatos."""
    if not isinstance(payload, dict):
        return ""
    for chave in ("LinkAcesso", "link_acesso", "link_documento", "link_processo", "link", "Link"):
        val = payload.get(chave)
        if isinstance(val, str) and val.strip().startswith("http"):
            return val.strip()
    for aninhado in ("data", "dados", "resultado", "sei", "documento", "procedimento"):
        sub = payload.get(aninhado)
        if isinstance(sub, dict):
            encontrado = _extrair_link_acesso_sei(sub)
            if encontrado:
                return encontrado
    return ""


def get_link_processo_sei_service(processo: str, id_unidade: str = SEI_UNIDADE_SUAP) -> dict:
    """
    Obtém o LinkAcesso de um processo SEI para a unidade SUAP (06631),
    seguindo o padrão do Sistema de Licença Prêmio com fallback seguro.
    """
    proc_limpo = str(processo or "").strip()
    if not proc_limpo:
        return {"status": "error", "message": "Número do processo não informado."}

    api_env = (os.getenv("API_BASE_URL") or "").rstrip("/")
    bases_sei = [SEI_API_BASE_PROD]
    if api_env and api_env != SEI_API_BASE_PROD:
        bases_sei.append(api_env)

    payload_consulta = {
        "IdUnidade": str(id_unidade or SEI_UNIDADE_SUAP),
        "ProtocoloProcedimento": proc_limpo,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "N",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N",
    }

    ultimo_erro = "Link do processo não encontrado no SEI."
    for base in bases_sei:
        try:
            resp = requests_session.post(
                f"{base}/api/sei_api/consultar_procedimento",
                json=payload_consulta,
                timeout=20,
            )
            dados = resp.json() if resp.content else {}
            link = _extrair_link_acesso_sei(dados)
            if resp.status_code == 200 and link:
                return {"status": "success", "link": link}
            if isinstance(dados, dict) and dados.get("message"):
                ultimo_erro = dados["message"]
        except Exception as e:
            logging.warning(f"Falha ao consultar LinkAcesso do processo {proc_limpo} em {base}: {e}")

    # Fallback para o BFF do Sistema de Licença Prêmio caso o processo esteja aberto em outra unidade
    if api_env:
        try:
            resp_lp = requests_session.post(
                f"{api_env}/api/sistema_de_licenca_premio/get_link_processo",
                json={"processo": proc_limpo},
                timeout=20,
            )
            dados_lp = resp_lp.json() if resp_lp.content else {}
            link_lp = _extrair_link_acesso_sei(dados_lp)
            if resp_lp.status_code == 200 and link_lp:
                return {"status": "success", "link": link_lp}
        except Exception as e:
            logging.warning(f"Fallback LP get_link_processo falhou para {proc_limpo}: {e}")

    return {"status": "error", "message": ultimo_erro}


def get_link_documento_sei_service(protocolo_documento: str, id_unidade: str = SEI_UNIDADE_SUAP) -> dict:
    """
    Obtém o LinkAcesso de um documento SEI pelo número do documento (DocumentoFormatado),
    seguindo o padrão do Sistema de Licença Prêmio com fallback seguro.
    """
    doc_limpo = str(protocolo_documento or "").strip()
    if not doc_limpo:
        return {"status": "error", "message": "Número do documento não informado."}

    api_env = (os.getenv("API_BASE_URL") or "").rstrip("/")
    bases_sei = [SEI_API_BASE_PROD]
    if api_env and api_env != SEI_API_BASE_PROD:
        bases_sei.append(api_env)

    payload_consulta = {
        "IdUnidade": str(id_unidade or SEI_UNIDADE_SUAP),
        "ProtocoloDocumento": doc_limpo,
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAssinaturas": "N",
        "SinRetornarPublicacao": "N",
        "SinRetornarCampos": "N",
        "SinRetornarBlocos": "N",
    }

    ultimo_erro = "Link do documento não encontrado no SEI."
    for base in bases_sei:
        try:
            resp = requests_session.post(
                f"{base}/api/sei_api/consultar_documento",
                json=payload_consulta,
                timeout=20,
            )
            dados = resp.json() if resp.content else {}
            link = _extrair_link_acesso_sei(dados)
            if resp.status_code == 200 and link:
                return {"status": "success", "link": link}
            if isinstance(dados, dict) and dados.get("message"):
                ultimo_erro = dados["message"]
        except Exception as e:
            logging.warning(f"Falha ao consultar LinkAcesso do documento {doc_limpo} em {base}: {e}")

    if api_env:
        try:
            resp_lp = requests_session.post(
                f"{api_env}/api/sistema_de_licenca_premio/get_link_documento",
                json={"protocolo_documento": doc_limpo},
                timeout=20,
            )
            dados_lp = resp_lp.json() if resp_lp.content else {}
            link_lp = _extrair_link_acesso_sei(dados_lp)
            if resp_lp.status_code == 200 and link_lp:
                return {"status": "success", "link": link_lp}
        except Exception as e:
            logging.warning(f"Fallback LP get_link_documento falhou para {doc_limpo}: {e}")

    return {"status": "error", "message": ultimo_erro}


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

        link_documento = _extrair_link_acesso_sei(data_resp)
        if not link_documento and documento_gerado:
            try:
                res_doc = get_link_documento_sei_service(str(documento_gerado), SEI_UNIDADE_SUAP)
                if res_doc.get("status") == "success":
                    link_documento = res_doc.get("link") or ""
            except Exception as e:
                logging.warning(f"Erro ao obter link do documento {documento_gerado}: {e}")

        link_processo = ""
        if processo:
            try:
                res_proc = get_link_processo_sei_service(str(processo), SEI_UNIDADE_SUAP)
                if res_proc.get("status") == "success":
                    link_processo = res_proc.get("link") or ""
            except Exception as e:
                logging.warning(f"Erro ao obter link do processo {processo}: {e}")

        if documento_gerado:
            registrar_log_documento_aposentadoria(
                processo=processo,
                evento=documento_gerado,
                documento_gerado="Histórico Funcional",
                conteudo_documento=html_preview,
                link_acesso=link_documento,
                unidade=SEI_UNIDADE_SUAP,
                status=STATUS_LOG_APOSENTADORIA,
            )

        msg = (
            f"Histórico Funcional ({documento_gerado}) gerado no SEI com sucesso!"
            if documento_gerado
            else "Histórico Funcional gerado no SEI com sucesso!"
        )
        return {
            "status": "success",
            "message": msg,
            "documento": documento_gerado,
            "link_documento": link_documento,
            "link_processo": link_processo,
            "sei": data_resp,
            "html": html_preview,
        }, 200

    return {
        "status": "error",
        "message": data_resp.get("message") or "Erro desconhecido ao criar documento no SEI.",
        "sei": data_resp,
    }, 400