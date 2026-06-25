"""Geração do relatório de ocorrências em PDF (ReportLab)."""

from __future__ import annotations

import logging
import unicodedata
from datetime import date, datetime
from xml.sax.saxutils import escape
import sys
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, portrait
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    CondPageBreak,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    paraparser,
)
from pypdf import PdfReader, PdfWriter

logger = logging.getLogger(__name__)

pdfmetrics.registerFont(TTFont("ComicSans", r"C:\Windows\Fonts\comic.ttf"))
pdfmetrics.registerFont(TTFont("ComicSans-Bold", r"C:\Windows\Fonts\comicbd.ttf"))

GRUPOS_ORDEM = [
    "com_remuneracao",
    "sem_remuneracao",
    "ferias",
    "cargo_em_comissao",
    "funcao_comissionada",
    "gratificacao",
    "cessao",
]
GRUPOS_LABEL = {
    "com_remuneracao": "Licenças Remuneradas",
    "sem_remuneracao": "Licenças sem Remuneração",
    "ferias": "Férias",
    "cargo_em_comissao": "Cargos em Comissão",
    "funcao_comissionada": "Funções Comissionadas",
    "gratificacao": "Gratificações",
    "cessao": "Cessão e Disposição",
}

FONTE = "Helvetica"
FONTE_NEGRITO = "Helvetica-Bold"

COLOR_FUNDO_INSS = colors.HexColor("#FFE0B2")


def _logotipo_seduc_abs_path() -> str:
    """Resolve o caminho absoluto da logo PNG no dev e no executavel PyInstaller."""
    rel_path = Path("templates") / "relatorio_de_ocorrencias" / "imagens" / "seduc.png"
    candidatos: list[Path] = []

    if getattr(sys, "frozen", False):
        meipass = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        exe_dir = Path(sys.executable).resolve().parent
        candidatos.extend(
            [
                meipass / "app" / rel_path,
                meipass / rel_path,
                exe_dir / "app" / rel_path,
                exe_dir / rel_path,
            ]
        )
    else:
        app_dir = Path(__file__).resolve().parent.parent.parent
        candidatos.extend(
            [
                app_dir / rel_path,
                app_dir / "static" / "base" / "login" / "LogoSeduc.jpg",
            ]
        )

    for caminho in candidatos:
        if caminho.is_file():
            return str(caminho)

    return str(candidatos[0])


styles = getSampleStyleSheet()
    
secao_style = ParagraphStyle(
    "secao_style",
    parent=styles["Heading4"],
    fontName=FONTE,
    keepWithNext=False,
    spaceAfter=2 * mm,
)

normal_style = styles["BodyText"]
normal_style.fontSize = 8
normal_style.leading = 10

titulo_style = ParagraphStyle(
    "titulo_style",
    fontName = FONTE,
    fontSize=18,
    leading=22,
    alignment=TA_CENTER,
    spaceAfter=6 * mm,
    keepWithNext = True
)

celula_style = ParagraphStyle(
    "celula_style",
    fontName = FONTE,
    parent=normal_style,
    fontSize=8,
    leading=9,
    wordWrap="CJK",
    splitLongWords=True,
)

# estilo centralizado para datas
celula_justify_center = ParagraphStyle(
    "celula_justify_center",
    fontName = FONTE,
    parent=celula_style,
    alignment=TA_CENTER,
)

sub_style = ParagraphStyle(
        "sub_style",
        parent=titulo_style,
        fontSize=9,
        spaceAfter=1 * mm,
        keepWithNext = True
    )

def _texto(valor, justify="left", riscado=False):
    if valor is None:
        texto = "-"
    else:
        texto = str(valor).strip()
        texto = texto if texto else "-"

    if justify == "center":
        style = celula_justify_center
    else:
        style = celula_style

    if riscado:
        return Paragraph(f"<strike>{escape(texto)}</strike>", style)
    return Paragraph(texto, style)


def _ocorrencia_invalidada(item: dict) -> bool:
    v = item.get("data_de_invalidacao")
    if v is None:
        return False
    if isinstance(v, str) and not str(v).strip():
        return False
    return True

def _formatar_data_iso(data_iso):
    if not data_iso or not isinstance(data_iso, str):
        return "-"
    if len(data_iso) >= 10 and data_iso[4] == "-" and data_iso[7] == "-":
        ano, mes, dia = data_iso[:10].split("-")
        return f"{dia}/{mes}/{ano}"
    return data_iso


def _parse_data_ocorrencia_bruta(valor) -> date | None:
    if not valor:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if len(texto) >= 10 and texto[4] == "-" and texto[7] == "-":
        try:
            return date(int(texto[:4]), int(texto[5:7]), int(texto[8:10]))
        except ValueError:
            pass
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto[:19], fmt).date()
        except ValueError:
            continue
    return None


def _normalizar_tipo_grupo_cargo(s: str | None) -> str:
    if not s:
        return ""
    nfd = unicodedata.normalize("NFD", str(s).strip())
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower()


def _tipo_grupo_contrato_ou_comissao(tipo: str | None) -> bool:
    t = _normalizar_tipo_grupo_cargo(tipo)
    if not t:
        return False
    if "contrato temporario" in t:
        return True
    return "cargo" in t and "comissao" in t


TIPO_OCORRENCIA_INSS = "Licença para Tratamento de Saúde"


def _tipo_ocorrencia_eh_licenca_tratamento_saude(item: dict) -> bool:
    raw = item.get("tipo_de_ocorrencia")
    if raw is None:
        return False
    return _normalizar_tipo_grupo_cargo(str(raw)) == _normalizar_tipo_grupo_cargo(TIPO_OCORRENCIA_INSS)


def _dias_corridos_inclusivos_ocorrencia(item: dict) -> tuple[int | None, bool]:
    if _ocorrencia_invalidada(item):
        return None, False
    di = _parse_data_ocorrencia_bruta(item.get("data_de_inicio"))
    if not di:
        return None, False
    df = _parse_data_ocorrencia_bruta(item.get("data_de_termino"))
    ate_hoje = False
    if not df:
        df = date.today()
        ate_hoje = True
    if df < di:
        return None, False
    return (df - di).days + 1, ate_hoje


TIPO_LICENCA_PREMIO = "Licença-Prêmio"


def _eh_licenca_premio(item: dict) -> bool:
    raw = item.get("tipo_de_ocorrencia")
    if raw is None:
        return False
    return _normalizar_tipo_grupo_cargo(str(raw)) == _normalizar_tipo_grupo_cargo(TIPO_LICENCA_PREMIO)


def _particionar_com_remuneracao(itens: list) -> tuple[list, list]:
    lp = [x for x in itens if _eh_licenca_premio(x)]
    demais = [x for x in itens if not _eh_licenca_premio(x)]
    return lp, demais


NOTA_CONTAGEM_ATE_HOJE = "* Contagem até o dia de hoje."


def _montar_tabela_ocorrencias_grupo(
    cabecalho: dict,
    itens: list,
    col_widths: list,
    *,
    incluir_header: bool = True,
) -> tuple[Table | None, bool, bool]:
    """Monta a tabela ReportLab de ocorrências. Retorna (tabela ou None, houve linha INSS, contagem até hoje)."""
    if not itens:
        return None, False, False

    header_cells = [
        "Tipo de ocorrência",
        "Dias",
        "Data transação",
        "Data início",
        "Data termino",
        "Data invalidação",
        "Dados invalidação",
    ]
    table_data: list = [header_cells] if incluir_header else []
    linhas_destaque: list[int] = []
    possui_linha_inss_local = False
    possui_contagem_ate_hoje_local = False
    for item in itens:
        dias_val, ate_hoje = _dias_corridos_inclusivos_ocorrencia(item)
        if ate_hoje:
            possui_contagem_ate_hoje_local = True
        if dias_val is None:
            dias_txt = "-"
        elif ate_hoje:
            dias_txt = f"{dias_val}*"
        else:
            dias_txt = str(dias_val)
        invalidada = _ocorrencia_invalidada(item)
        if _linha_destaca_inss(cabecalho, item):
            possui_linha_inss_local = True
            linhas_destaque.append(len(table_data))
        table_data.append(
            [
                _texto(item.get("tipo_de_ocorrencia"), riscado=invalidada),
                _texto(dias_txt, "center", invalidada),
                _texto(_formatar_data_iso(item.get("data_da_transacao")), "center", invalidada),
                _texto(_formatar_data_iso(item.get("data_de_inicio")), "center", invalidada),
                _texto(_formatar_data_iso(item.get("data_de_termino")), "center", invalidada),
                _texto(_formatar_data_iso(item.get("data_de_invalidacao")), "center"),
                _texto(item.get("dados_da_invalidacao"), "center"),
            ]
        )

    primeira_linha_dados = 1 if incluir_header else 0
    table_cmds = [
        ("GRID", (0, 0), (-1, -1), 0.25, colors.gray),
        ("FONTNAME", (0, primeira_linha_dados), (-1, -1), FONTE),
        ("FONTSIZE", (0, primeira_linha_dados), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if incluir_header:
        table_cmds.extend(
            [
                ("ALIGN", (1, 0), (5, 0), "CENTER"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                ("FONTNAME", (0, 0), (-1, 0), FONTE_NEGRITO),
                ("FONTSIZE", (0, 0), (-1, 0), 7),
            ]
        )
    for r in linhas_destaque:
        table_cmds.append(("BACKGROUND", (0, r), (-1, r), COLOR_FUNDO_INSS))

    table = Table(
        table_data,
        repeatRows=(1 if incluir_header else 0),
        splitByRow=1,
        colWidths=col_widths,
    )
    table.setStyle(TableStyle(table_cmds))
    return table, possui_linha_inss_local, possui_contagem_ate_hoje_local


def _flush_tabela_pendente(story, pendente, *, com_nota_contagem=False):
    """Despeja tabela pendente.

    Com nota: a tabela principal quebra entre páginas (repeatRows); só a última linha + texto
    ficam em KeepTogether — a mensagem abaixo da grade, sem mover a tabela inteira.
    """
    if pendente is None:
        return
    story.extend(pendente["prefix"])

    if not com_nota_contagem:
        story.append(pendente["table"])
        story.append(Spacer(1, 4 * mm))
        return

    itens = pendente.get("itens") or []
    cabecalho_pdf = pendente["cabecalho"]
    col_widths = pendente["col_widths"]
    nota = Paragraph(NOTA_CONTAGEM_ATE_HOJE, celula_style)
    bloco_nota = [Spacer(1, 2 * mm), nota, Spacer(1, 3 * mm)]

    if len(itens) <= 1:
        table, _, _ = _montar_tabela_ocorrencias_grupo(cabecalho_pdf, itens, col_widths)
        if table is not None:
            story.append(KeepTogether([table, *bloco_nota]))
        story.append(Spacer(1, 4 * mm))
        return

    main_table, _, _ = _montar_tabela_ocorrencias_grupo(cabecalho_pdf, itens[:-1], col_widths)
    tail_table, _, _ = _montar_tabela_ocorrencias_grupo(
        cabecalho_pdf, itens[-1:], col_widths, incluir_header=False
    )

    if main_table is not None:
        story.append(main_table)
    if tail_table is not None:
        story.append(KeepTogether([tail_table, *bloco_nota]))
    story.append(Spacer(1, 4 * mm))


def _linha_destaca_inss(cabecalho: dict, item: dict) -> bool:
    if _ocorrencia_invalidada(item):
        return False
    if not _tipo_ocorrencia_eh_licenca_tratamento_saude(item):
        return False
    dias, _ = _dias_corridos_inclusivos_ocorrencia(item)
    if dias is None or dias <= 15:
        return False
    return _tipo_grupo_contrato_ou_comissao(cabecalho.get("tipo_grupo_cargo"))


def build_relatorio_ocorrencias_pdf(cabecalho, periodo, ocorrencias_por_grupo, mensagem_ocorrencias=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=portrait(A4),
        # leftMargin = 30 * mm,
        # rightMargin = 20 * mm,
        # topMargin = 30 * mm,
        # bottomMargin = 20 * mm,
    )

    story = []
                     
    # story.append(Paragraph("Relatório de Ocorrências", titulo_style))
    # story.append(Spacer(1, 4 * mm))

    cabecalho_data = [
        ["Servidor:", _texto(cabecalho.get("nome_servidor")), "CPF:", _texto(cabecalho.get("cpf"))],
        ["Cargo:", _texto(cabecalho.get("cargo")),"Sexo:", _texto(cabecalho.get("sexo"))],
        ["Idade:", _texto(cabecalho.get("idade")), "Data de inicio:", _texto(cabecalho.get("data_inicio"))],
        ["Lotação:", _texto(cabecalho.get("lotacao")), "Início da função:", _texto(cabecalho.get("data_inicio_funcao"))],
        ["Vínculo:", _texto(cabecalho.get("numero_vinculo")), "Tempo de serviço:", _texto(cabecalho.get("tempo_de_servico")),],
        ["Função:", _texto(cabecalho.get("funcao")),  "Tempo na função:", _texto(cabecalho.get("tempo_na_funcao"))],
    ]

    cabecalho_table = Table(cabecalho_data, colWidths=[15 * mm, 112 * mm, 28 * mm, 30 * mm])
    cabecalho_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.3, colors.gray),
                ("BACKGROUND", (0, 0), (0, -1), colors.lightblue),
                ("BACKGROUND", (2, 0), (2, -1), colors.lightblue),
                ("FONTNAME", (0, 0), (-1, -1), FONTE),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )

    bloco_inicial = [
        Paragraph("Relatório de Ocorrências", titulo_style),
        cabecalho_table,
    ]
    story.append(CondPageBreak(6 * mm))
    story.extend(bloco_inicial) 
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph(f"{periodo}:", sub_style))

    total_ocorrencias = sum(len(ocorrencias_por_grupo.get(g) or []) for g in GRUPOS_ORDEM)
    if total_ocorrencias == 0 and mensagem_ocorrencias:
        story.append(Spacer(1, 3 * mm))
        story.append(_texto(mensagem_ocorrencias, "center"))

    col_widths = [ 82 * mm, 10 * mm, 20 * mm, 17 * mm, 16 * mm, 23 * mm, 24 * mm]

    possui_linha_inss = False
    possui_contagem_ate_hoje = False
    tabela_pendente = None

    for grupo in GRUPOS_ORDEM:
        itens = ocorrencias_por_grupo.get(grupo) or []
        if not itens:
            continue

        story.append(CondPageBreak(15 * mm))

        if grupo == "com_remuneracao":
            lp, demais = _particionar_com_remuneracao(itens)
            story.append(Paragraph(GRUPOS_LABEL.get(grupo, grupo), secao_style))
            for subtitle, subitens in (
                (None, demais),
                ("Licença-Prêmio", lp),
            ):
                if not subitens:
                    continue
                table, pinss, pate_hoje = _montar_tabela_ocorrencias_grupo(cabecalho, subitens, col_widths)
                if table is None:
                    continue
                possui_linha_inss = possui_linha_inss or pinss
                possui_contagem_ate_hoje = possui_contagem_ate_hoje or pate_hoje
                prefix = [Paragraph(subtitle, secao_style)] if subtitle else []
                _flush_tabela_pendente(story, tabela_pendente)
                tabela_pendente = {
                    "prefix": prefix,
                    "table": table,
                    "itens": subitens,
                    "cabecalho": cabecalho,
                    "col_widths": col_widths,
                }
            continue

        table, pinss, pate_hoje = _montar_tabela_ocorrencias_grupo(cabecalho, itens, col_widths)
        if table is None:
            continue
        possui_linha_inss = possui_linha_inss or pinss
        possui_contagem_ate_hoje = possui_contagem_ate_hoje or pate_hoje
        _flush_tabela_pendente(story, tabela_pendente)
        tabela_pendente = {
            "prefix": [Paragraph(GRUPOS_LABEL.get(grupo, grupo), secao_style)],
            "table": table,
            "itens": itens,
            "cabecalho": cabecalho,
            "col_widths": col_widths,
        }

    _flush_tabela_pendente(
        story,
        tabela_pendente,
        com_nota_contagem=possui_contagem_ate_hoje,
    )

    if possui_linha_inss:
        story.append(
            Paragraph(
                "Legenda: Tratamentos de Saúde, em vínculos de "
                "contrato temporário ou cargo em comissão, com mais de 15 dias (a partir do 16.º dia)"
                "a partir do 16.º dia o pagamento é feito pelo INSS.",
                celula_style,
            )
        )
        story.append(Spacer(1, 3 * mm))

    def desenhar_rodape_e_logo(canvas, doc):
        canvas.saveState()

        # --- Linha separadora do rodapé ---
        y_linha = 15 * mm
        canvas.setLineWidth(0.3)
        canvas.line(doc.leftMargin, y_linha, doc.pagesize[0] - doc.rightMargin, y_linha)

        # --- Texto do rodapé ---
        canvas.setFont(FONTE, 8)
        canvas.drawString(doc.leftMargin, 9 * mm, "Portal SGDP")
        canvas.drawCentredString(doc.pagesize[0] / 2, 9 * mm, f"Relatório de Ocorrências - {cabecalho.get('gerado_em') or '-'}")

        # --- Logo no canto superior direito ---
        logo_path = _logotipo_seduc_abs_path()
        largura_logo = 28 * 2 * mm
        altura_logo = 12 * 2 * mm
        x = doc.pagesize[0] - doc.rightMargin - largura_logo
        y = doc.pagesize[1] - doc.topMargin + 2 * mm
        if Path(logo_path).is_file():
            canvas.drawImage(
                logo_path,
                x, y,
                width=largura_logo,
                height=altura_logo,
                preserveAspectRatio=True,
                mask="auto",
            )
        else:
            logger.warning("Logo do PDF nao encontrada em: %s", logo_path)
        canvas.restoreState()

    doc.build(story,
        onFirstPage=desenhar_rodape_e_logo,
        onLaterPages=desenhar_rodape_e_logo,
        )

    # 2a passada: adiciona Página Número/Total
    buffer.seek(0)
    reader = PdfReader(buffer)
    writer = PdfWriter()
    total_paginas = len(reader.pages)
    for i, page in enumerate(reader.pages, start=1):
        largura = float(page.mediabox.width)
        altura = float(page.mediabox.height)
        overlay_buffer = BytesIO()
        c = rl_canvas.Canvas(overlay_buffer, pagesize=(largura, altura))
        c.setFont(FONTE, 8)
        c.drawRightString(
            largura - doc.rightMargin,
            9 * mm,
            f"Página {i}/{total_paginas}"
        )
        c.save()
        overlay_buffer.seek(0)
        overlay_page = PdfReader(overlay_buffer).pages[0]
        page.merge_page(overlay_page)
        writer.add_page(page)
    buffer_final = BytesIO()
    writer.write(buffer_final)
    buffer_final.seek(0)
    return buffer_final.getvalue()
