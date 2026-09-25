from reportlab.platypus import SimpleDocTemplate
from reportlab.lib.pagesizes import A4, portrait
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    Table, TableStyle, Paragraph, Spacer
)
from reportlab.platypus.flowables import HRFlowable, Flowable
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pathlib import Path
import os
import logging

# --- Estilos ---
FONTE='Helvetica'
FONTE_NEGRITO='Helvetica-Bold'

CELL_STYLE = ParagraphStyle("CellStyle", fontName=FONTE, fontSize=8, leading=10)
CELL_STYLE_BOLD = ParagraphStyle("CellStyleBold", fontName=FONTE_NEGRITO, fontSize=8, leading=10)
SECTION_TITLE = ParagraphStyle(
    "SectionTitle", fontName=FONTE_NEGRITO, fontSize=14, leading=18,
    spaceBefore=10, spaceAfter=6
)
SUBSECTION_TITLE = ParagraphStyle(
    "SubsectionTitle", fontName=FONTE_NEGRITO, fontSize=12, leading=16,
    spaceBefore=6, spaceAfter=4
)
HEADER_TITLE = ParagraphStyle(
    "HeaderTitle", fontName=FONTE_NEGRITO, fontSize=22, leading=26
)

class BookmarkFlowable(Flowable):
    """Flowable invisível que marca uma posição no documento."""
    def __init__(self, key):
        super().__init__()
        self._key = key

    def wrap(self, availWidth, availHeight):
        return (0, 0)

    def draw(self):
        canv = self.canv
        canv.bookmarkHorizontalAbsolute(
            key=self._key,
            top=canv._y if hasattr(canv, '_y') else 0,
            left=3 * cm
        )

class PromoveDocTemplate(SimpleDocTemplate):
    """DocTemplate customizado que adiciona outlines via afterFlowable."""

    def afterFlowable(self, flowable):
        # Se o flowable tem atributos de bookmark, registra o outline
        if hasattr(flowable, '_bookmark_key'):
            self.canv.addOutlineEntry(
                flowable._bookmark_title,
                flowable._bookmark_key,
                level=flowable._bookmark_level,
                closed=False
            )

def gerar_relatorio_progressao_service():
    servidor = "EDUARDO"
    save_dir = r"C:\Users\04278166109\Documents\relatorios_promove"
    file_name = os.path.join(save_dir, f"promove_{servidor}.pdf")
    pagesize = portrait(A4)

    doc = PromoveDocTemplate(
        file_name,
        pagesize=pagesize,
        leftMargin=3 * cm,
        rightMargin=2 * cm,
        topMargin=3 * cm,
        bottomMargin=2 * cm,
    )

    story = []

    # --- Cabeçalho ---
    story.extend(_construir_cabecalho_seduc(pagesize))
    story.append(Spacer(1, 15))

    # --- Seção 1: Dados pessoais ---
    bm_dados = _make_bookmark("sec_dados_pessoais", "1. Dados pessoais", 0)
    story.append(bm_dados)
    story.append(Paragraph("1. Dados pessoais", SECTION_TITLE))

    # --- Seção 1.1: Dados do servidor ---
    bm_servidor = _make_bookmark("sec_dados_servidor", "1.1 Dados do servidor", 1)
    story.append(bm_servidor)
    story.append(Paragraph("1.1 Dados do servidor", SUBSECTION_TITLE))

    # --- Tabela ---
    story.append(_construir_tabela_servidor(pagesize))

    doc.build(
        story,
        onFirstPage=_desenhar_logo_seduc,
        onLaterPages=_desenhar_logo_seduc,
    )

def _make_bookmark(key: str, title: str, level: int) -> BookmarkFlowable:
    """Cria um BookmarkFlowable com metadata para o outline."""
    bf = BookmarkFlowable(key)
    bf._bookmark_key = key
    bf._bookmark_title = title
    bf._bookmark_level = level
    return bf

def _construir_cabecalho_seduc(pagesize: tuple) -> list:
    flowables = []
    flowables.append(Paragraph("RELATÓRIO PROMOVE", HEADER_TITLE))
    flowables.append(Spacer(1, 4))
    flowables.append(HRFlowable(
        width=pagesize[0] - (5 * cm),
        thickness=1,
        color=colors.black,
        spaceBefore=2,
        spaceAfter=2,
    ))
    return flowables

def _construir_tabela_servidor(pagesize: tuple) -> Table:
    largura_util = pagesize[0] - (5 * cm)

    data = [
        [
            Paragraph("Nome:", CELL_STYLE_BOLD), Paragraph("@nome_servidor@", CELL_STYLE),
            Paragraph("CPF:", CELL_STYLE_BOLD), Paragraph("@cpf_servidor@", CELL_STYLE)
        ],
        [
            Paragraph("E-mail:", CELL_STYLE_BOLD), Paragraph("@e_mail_servidor@", CELL_STYLE),
            Paragraph("Nível atual:", CELL_STYLE_BOLD), Paragraph("@nivel_servidor@", CELL_STYLE)
        ],
        [
            Paragraph("Cargo efetivo:", CELL_STYLE_BOLD), Paragraph("@cargo_efetivo_servidor@", CELL_STYLE),
            Paragraph("Vínculo:", CELL_STYLE_BOLD), Paragraph("@vinculo_servidor@", CELL_STYLE)
        ],
        [
            Paragraph("Órgão de origem:", CELL_STYLE_BOLD),
            Paragraph("@orgao_origem_servidor@", CELL_STYLE),
            Paragraph("Órgão de lotação:", CELL_STYLE_BOLD), Paragraph("@orgao_lotacao_servidor@", CELL_STYLE)
        ],
        [
            Paragraph("Unidade de lotação:", CELL_STYLE_BOLD), Paragraph("@unidade_lotacao_servidor@", CELL_STYLE),
            Paragraph("Aposentadoria especial?", CELL_STYLE_BOLD), Paragraph("@aposentadoria_especial_servidor@", CELL_STYLE)
        ]
    ]

    return Table(
        data=data,
        colWidths=[
            largura_util * 0.15,
            largura_util * 0.40,
            largura_util * 0.20,
            largura_util * 0.25,
        ],
        style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]),
    )

def _desenhar_logo_seduc(canv: canvas, doc):
    try:
        logo_path = _logotipo_seduc_abs_path()
        largura_logo = 30 * 2 * mm
        altura_logo = 14 * 2 * mm
        pagesize = doc.pagesize

        x = pagesize[0] - largura_logo - (2 * cm)
        y = pagesize[1] - altura_logo - (3 * cm)

        if Path(logo_path).is_file():
            canv.drawImage(
                image=logo_path,
                x=x, y=y,
                width=largura_logo, height=altura_logo,
                preserveAspectRatio=True,
                mask="auto",
            )
        else:
            logging.error("Logo do PDF nao encontrada em: %s", logo_path)
    except Exception as e:
        logging.error("Erro Service: desenhar_logo_seduc. Erro: %s", e)