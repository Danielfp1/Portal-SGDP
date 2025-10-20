# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from typing import Optional
import logging
import zipfile
import time
import shutil

# Imports de terceiros
import PyPDF2
import tkinter as tk
from tkinter import filedialog

# Imports locais

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def select_file() -> str:
    """Opens a file dialog for the user to select a file."""

    # Set up the Tkinter root and hide the main window
    root = tk.Tk()
    root.withdraw()  # Hide the main window

    # Create a topmost temporary window to be the parent
    parent = tk.Toplevel(root)
    parent.attributes('-topmost', True)
    parent.withdraw()  # Hide the parent window itself

    file_path = filedialog.askopenfilename(
        title="Selecione o arquivo.",
        filetypes=(("Text files", "*.xlsx"), ("All files", "*.*")),
        parent=parent
    )

    # Return the selected file path or raise an exception if no file was selected
    if file_path:
        return file_path
    
    else:
        raise Exception("Nenhum arquivo selecionado.")
    

def remover(filepath: str) -> bool:
    """
    Remove um arquivo do sistema.

    Args:
        filepath (str): Caminho do arquivo a ser removido.

    Returns:
        bool: Indica se o arquivo foi removido com sucesso.
    """

    try:
        logging.info(f"Removendo arquivo {filepath}.")
        os.remove(filepath)
        logging.info(f"Arquivo {filepath} removido com sucesso.")
        return True
    except FileNotFoundError:
        logging.error(f"Arquivo {filepath} não encontrado.")
        return False
    except PermissionError:
        logging.error(f"Permissão negada para remover o arquivo {filepath}.")
        return False
    except Exception as e:
        logging.error(f"Erro ao remover o arquivo {filepath}: {e}")
        return False
    

def unzipar(filepath: str, extract_path: str) -> bool:
    """
    Extrai um arquivo zipado.

    Args:
        filepath (str): Caminho do arquivo zipado.
        extract_path (str): Caminho onde o arquivo será extraído.

    Returns:
        bool: Indica se o arquivo foi extraído com sucesso.
    """

    try:
        logging.info(f"Extraindo arquivo {filepath}.")
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            zip_ref.extractall(extract_path)
        logging.info(f"Arquivo {filepath} extraído com sucesso.")
        return True
    
    except FileNotFoundError:
        logging.error(f"Arquivo {filepath} não encontrado.")
        return False
    
    except PermissionError:
        logging.error(f"Permissão negada para extrair o arquivo {filepath}.")
        return False
    
    except Exception as e:
        logging.error(f"Erro ao extrair o arquivo {filepath}: {e}")
        return False
    

def limpar_diretorio(folder: str):
    """
    Limpa o diretório de arquivos temporários.
    """

    if not os.path.exists(folder):
        os.makedirs(folder)

    for filename in os.listdir(folder):
        file_path = os.path.join(folder, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print(f"Failed to delete {file_path}. Reason: {e}")


def contar_arquivos(folder: str) -> int:
    """
    Conta o número de arquivos em um diretório.
    """

    return len(os.listdir(folder))


def juntar_pdfs(search_dir: str, output_file: str) -> str:
    """
    Junta arquivos PDFs em determinada pasta em um único arquivo.

    Args:
        search_dir (str): O diretório onde os arquivos PDFs estão localizados.
        output_file (str): O nome completo do arquivo de saída com o caminho.
    """

    # Lista os arquivos do diretório e ordena por data de modificação
    files = [os.path.join(search_dir, f) for f in os.listdir(search_dir)]
    files = [f for f in files if os.path.isfile(f) and f.endswith('.pdf')]
    files.sort(key=lambda x: os.path.getmtime(x))

    # Junta os arquivos em um único PDF
    pdf_writer = PyPDF2.PdfWriter()
    for file in files:
        pdf_reader = PyPDF2.PdfReader(file)
        for page_num in range(len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            pdf_writer.add_page(page)

    # Salva o arquivo final
    with open(output_file, 'wb') as out:
        pdf_writer.write(out)


def contar_arquivos_2(folder: str, extension: Optional[str] = None) -> int:
    """
    Conta o número de arquivos em um diretório.
    """
    if not os.path.isdir(folder):
        return 0

    count = 0
    for filename in os.listdir(folder):
        if os.path.isfile(os.path.join(folder, filename)):
            if extension:
                if filename.lower().endswith(extension.lower()):
                    count += 1
            else:
                count += 1
    return count


def juntar_pdfs_2(search_dir: str, output_file: str) -> bool:
    """
    Junta arquivos PDFs em determinada pasta em um único arquivo.

    Args:
        search_dir (str): O diretório onde os arquivos PDFs estão localizados.
        output_file (str): O nome completo do arquivo de saída com o caminho.
    Returns: # MODIFIED
        bool: True se a junção for bem-sucedida, False caso contrário.
    """

    try:
        if not os.path.isdir(search_dir): 
            return False

        files = [os.path.join(search_dir, f) for f in os.listdir(search_dir)]
        files = [f for f in files if os.path.isfile(f) and f.lower().endswith('.pdf') and os.path.abspath(f) != os.path.abspath(output_file)]
        
        if not files:
            return False 

        files.sort(key=lambda x: os.path.getmtime(x))

        pdf_writer = PyPDF2.PdfWriter()
        pages_were_added = False
        for file_path in files:
            try:
                with open(file_path, 'rb') as f_pdf:
                    pdf_reader = PyPDF2.PdfReader(f_pdf)
                    if pdf_reader.pages:
                        for page_num in range(len(pdf_reader.pages)):
                            page = pdf_reader.pages[page_num]
                            pdf_writer.add_page(page)
                            pages_were_added = True
            except Exception:
                continue

        if not pages_were_added:
            return False

        with open(output_file, 'wb') as out:
            pdf_writer.write(out)
        return True
    except Exception:
        return False