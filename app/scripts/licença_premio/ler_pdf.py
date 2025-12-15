import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Users\06343161171\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"

from pdf2image import convert_from_path
import re

from app.config.config import create_context
from app.config.db import db

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        try:
            poppler_path=r"C:\Users\06343161171\poppler\Library\bin"
            # Caminho do seu PDF
            caminho_pdf = r"C:\Users\06343161171\Downloads\D_O_12-04-2002-Decreto_05-04-2002.pdf"

            # Converte PDF em imagens (uma imagem por página)
            paginas = convert_from_path(caminho_pdf, poppler_path=poppler_path)

            # Armazena texto extraído de todas as páginas
            texto_total = ""

            # Faz OCR em cada página
            for idx, pagina in enumerate(paginas):
                texto = pytesseract.image_to_string(pagina, lang="por")  # "por" = português
                texto_total += texto + "\n"

            # Busca datas no formato dd/mm/yyyy ou dd-mm-yyyy
            padrao_datas = r'\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}'
            datas_extraidas = re.findall(padrao_datas, texto_total)

            print("Datas encontradas no PDF:")
            for data in datas_extraidas:
                print(data)
        
        except Exception as e:
            print(e)