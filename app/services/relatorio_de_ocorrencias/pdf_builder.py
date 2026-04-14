"""Geração do relatório de ocorrências em PDF (ReportLab)."""

from __future__ import annotations

import logging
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
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from pypdf import PdfReader, PdfWriter

logger = logging.getLogger(__name__)

pdfmetrics.registerFont(TTFont("ComicSans", r"C:\Windows\Fonts\comic.ttf"))
pdfmetrics.registerFont(TTFont("ComicSans-Bold", r"C:\Windows\Fonts\comicbd.ttf"))

GRUPOS_ORDEM = ["com_remuneracao", "sem_remuneracao", "outro"]
GRUPOS_LABEL = {
    "com_remuneracao": "Licenças Remuneradas",
    "sem_remuneracao": "Licenças sem Remuneração",
    "outro": "Outros",
}

FONTE = "Helvetica"
FONTE_NEGRITO = "Helvetica-Bold"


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

def _texto(valor, justify="left"):
    if valor is None:
        texto = "-"
    else:
        texto = str(valor).strip()
        texto = texto if texto else "-"

    if justify == "center":
        style = celula_justify_center
    else:
        style = celula_style

    return Paragraph(texto, style)

def _formatar_data_iso(data_iso):
    if not data_iso or not isinstance(data_iso, str):
        return "-"
    if len(data_iso) >= 10 and data_iso[4] == "-" and data_iso[7] == "-":
        ano, mes, dia = data_iso[:10].split("-")
        return f"{dia}/{mes}/{ano}"
    return data_iso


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
    # story.append(KeepTogether(bloco_inicial)) # Para o titulo ficar junto com a tabela (from reportlab.platypus)
    story.extend(bloco_inicial) 
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph(f"{periodo}:", sub_style))

    total_ocorrencias = sum(len(ocorrencias_por_grupo.get(g) or []) for g in GRUPOS_ORDEM)
    if total_ocorrencias == 0 and mensagem_ocorrencias:
        story.append(Spacer(1, 3 * mm))
        story.append(_texto(mensagem_ocorrencias, "center"))

    headers = [
        "Tipo de ocorrência",
        "Data transação",
        "Data termino",
        "Data início",
        "Data invalidação",
        "Dados invalidação",
    ]

    col_widths = [ 80 * mm, 20 * mm, 18 * mm, 18 * mm, 24 * mm, 24 * mm]

    for grupo in GRUPOS_ORDEM:
        itens = ocorrencias_por_grupo.get(grupo) or []
        if not itens:
            continue

        # story.append(Paragraph(GRUPOS_LABEL.get(grupo, grupo), secao_style))
        # story.append(Spacer(1, 2 * mm))

        table_data = [headers]
        for item in itens:
            table_data.append(
                [
                    _texto(item.get("tipo_de_ocorrencia")),
                    _texto(_formatar_data_iso(item.get("data_da_transacao")), "center"),
                    _texto(_formatar_data_iso(item.get("data_de_termino")), "center"),
                    _texto(_formatar_data_iso(item.get("data_de_inicio")), "center"),
                    _texto(_formatar_data_iso(item.get("data_de_invalidacao")), "center"),
                    _texto(item.get("dados_da_invalidacao"), "center"),
                ]
            )

        table = Table(table_data, repeatRows=1, colWidths=col_widths)
        table.setStyle(
            TableStyle(
                [
                    # cabeçalhos específicos centralizados (linha 0)
                    ("ALIGN", (1, 0), (4, 0), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.gray),
                    ("BACKGROUND", (0, 0), (-1, 0),  colors.lightblue),
                    ("FONTNAME", (0, 0), (-1, 0), FONTE_NEGRITO),
                    ("FONTSIZE", (0, 0), (-1, 0), 7),
                    ("FONTNAME", (0, 1), (-1, -1), FONTE),
                    ("FONTSIZE", (0, 1), (-1, -1), 7),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 2),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    
                ]
            )
        )

        bloco_secao = [
            Paragraph(GRUPOS_LABEL.get(grupo, grupo), secao_style),
            # Spacer(1, 2 * mm),
            table
        ]

        story.append(CondPageBreak(15 * mm))

        # story.append(KeepTogether(bloco_secao))  # Para o titulo ficar junto com a tabela (from reportlab.platypus)
        story.extend(bloco_secao)
        story.append(Spacer(1, 4 * mm))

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
