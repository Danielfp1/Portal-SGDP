# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import zipfile
import time
import shutil

# Imports de terceiros
import PyPDF2

# Imports locais

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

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
    Junta arquivos PDFs em um único arquivo.

    Args:
        search_dir (str): O diretório onde os arquivos PDFs estão localizados.
        output_file (str): O nome completo do arquivo de saída com o caminho.

    Returns:
        int: O número de arquivos PDFs juntados.
    """

    # Lista os arquivos do diretório e ordena por data de modificação
    os.chdir(search_dir)
    files = filter(os.path.isfile, os.listdir(search_dir))
    files = [os.path.join(search_dir, f) for f in files]  # add path to each file
    files.sort(key=lambda x: os.path.getmtime(x))

    # Junta os arquivos em um único PDF
    pdf_writer = PyPDF2.PdfWriter()
    for file in files:

        # Ignora arquivos .tmp
        if not file.endswith('.pdf'):
            continue

        pdf_reader = PyPDF2.PdfReader(file)
        for page_num in range(len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            pdf_writer.add_page(page)

    # Salva o arquivo final
    with open(output_file, 'wb') as out:
        pdf_writer.write(out)

    # Retorna o caminho do arquivo final
    return len(files)