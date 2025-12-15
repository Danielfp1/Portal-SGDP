import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.config import create_context
from app.config.db import db

from pdf2image import convert_from_path
from paddleocr import PPStructureV3

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # pdf_path = r"C:\Users\06343161171\Downloads\D_O_12-04-2002-Decreto_05-04-2002.pdf"
        pdf_path = r"C:\Users\06343161171\Downloads\teste.pdf"
        # pages = convert_from_path(pdf_path, dpi=300)
        
        pipeline = PPStructureV3()
        result = pipeline.predict(input=pdf_path, visualize=False)

        print("oi")
        # for i, page in enumerate(pages):
        #     img_path = f"page_{i+1}.jpg"
        #     result = ocr(img_path)
        #     # save_structure_res(result, save_folder='output')