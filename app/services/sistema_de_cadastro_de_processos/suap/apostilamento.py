import re
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.services.sistema_de_cadastro_de_processos.suap.sei import abrir_arvore
from app.services.sistema_de_cadastro_de_processos.suap.utils import *
import time
import tempfile
import fitz  # PyMuPDF
import shutil

def determine_year_range(year):
    """Determine the year range based on the given year"""
    if 1988 <= year <= 1992:
        return "1988"
    elif 1993 <= year <= 1998:
        return "1993"
    elif 1999 <= year <= 2003:
        return "1999"
    elif year == 2004:
        return "2004"
    elif year == 2005:
        return "2005"
    elif 2006 <= year <= 2007:
        return "2006"
    elif 2008 <= year <= 2009:
        return "2008"
    elif year == 2010:
        return "2010"
    return None

def check_for_portaria(driver, process_number):
    """Check for Portaria document"""
    number_after_portaria = None
    try:
        # Step 1: Ensure the document tree is expanded
        # if not abrir_arvore(driver):
        #     raise Exception("Failed to expand the document tree.")
        # Step 2: Switch to the document tree iframe
        driver.switch_to.default_content()
        tree_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrArvore"]'))
        )
        driver.switch_to.frame(tree_iframe)
        time.sleep(1)
        # Step 3: Search for "Portaria - GOIASPREV" in the document tree
        document_elements = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.XPATH, '//a[contains(@class, "infraArvoreNo")]'))
        )
        # Reverse the list to search from bottom to top
        for element in reversed(document_elements):
            element_text = element.text
            if "Portaria - GOIASPREV" in element_text:
                # Extract and log the number after "Portaria - GOIASPREV"
                match = re.search(r'\((\d+)\)', element_text)
                if match:
                    number_after_portaria = match.group(1)
                    logging.info(f"PORTARIA - SEI: {number_after_portaria}")
                else:
                    logging.warning("No number found in 'Portaria - GOIASPREV'.")
                break
        else:
            logging.error("'Portaria - GOIASPREV' not found in the document tree.")
        return number_after_portaria  # Return as None if not found
    except Exception as ex:
        logging.error(f"Unexpected error during 'Portaria' processing: {ex}")
    # Return the extracted value
    return number_after_portaria

def extract_diario_date(pdf_path):
    """Extract date from Diário Oficial PDF"""
    diario_date = None
    try:
        # Step 1: Open the PDF and extract text from the first page
        with fitz.open(pdf_path) as pdf:
            first_page_text = pdf[0].get_text()  # Extracts text from the first page
        # Step 2: Search for the date pattern in the text
        date_pattern = r'\b[A-ZÀ-ÿ]+, \w+-FEIRA, (\d{1,2} DE [A-ZÀ-ÿ]+ DE \d{4})\b'
        match = re.search(date_pattern, first_page_text)
        # Step 3: If the date pattern is found, extract just the date part
        if match:
            date_only = match.group(1)  # Capture only the actual date part (e.g., "02 DE MAIO DE 2024")
            day_part_match = re.match(r"(\d)\s+DE", date_only)
            if day_part_match and len(day_part_match.group(1)) == 1:
                date_only = "0" + date_only
            diario_date = date_only.lower()  # Convert the date to lowercase
            
            logging.info(f"Diário Oficial de: {diario_date}")
        else:
            raise Exception("Diario date not found on the first page of the PDF.")
    except Exception as e:
        logging.error(f"Error extracting Diario date from PDF: {str(e)}")
    return diario_date

def check_diario_date(driver, process_number):
    """
    Downloads the Diário Oficial to a temporary location, extracts the date, and cleans up.
    """

    diario_date = None
    temp_download_dir = tempfile.mkdtemp()

    try:
        # Step 1: Ensure the document tree is expanded
        # if not abrir_arvore(driver):
        #     raise Exception("Failed to expand the document tree.")
            
        # Step 2: Switch to the document tree iframe
        driver.switch_to.default_content()
        tree_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrArvore"]'))
        )
        driver.switch_to.frame(tree_iframe)
        
        # Step 3: Search for "Diário Oficial" in the document tree
        document_elements = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.XPATH, '//a[contains(@class, "infraArvoreNo")]'))
        )
        diario_found = False
        for element in reversed(document_elements):
            if element.text.startswith("Diário Oficial"):
                driver.execute_script("arguments[0].scrollIntoView(true);", element)
                time.sleep(1)
                try:
                    element.click()
                except Exception as e:
                    logging.warning(f"Regular click failed: {str(e)}. Trying JavaScript click.")
                    driver.execute_script("arguments[0].click();", element)
                
                diario_found = True
                break
            elif element.text.startswith("ANEXO Diário Ofício"):
                driver.execute_script("arguments[0].scrollIntoView(true);", element)
                time.sleep(1)
                try:
                    element.click()
                except Exception as e:
                    logging.warning(f"Regular click failed: {str(e)}. Trying JavaScript click.")
                    driver.execute_script("arguments[0].click();", element)
                
                diario_found = True
                break
        
        if not diario_found:
            raise Exception("'Diário Oficial' document not found in tree.")

        # --- Configure download to the temporary directory ---
        driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": temp_download_dir  # Use our temp directory
        })
        
        # Click "open in new tab" to trigger the download
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)
        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)
        open_in_new_tab_button = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="divArvoreInformacao"]/a'))
        )
        open_in_new_tab_button.click()
        
        # --- Wait for the download to complete in the temp folder ---
        downloaded_file_path = None
        wait_time = 0
        max_wait_time = 20 # Wait up to 20 seconds for the download
        while not downloaded_file_path and wait_time < max_wait_time:
            time.sleep(1)
            wait_time += 1
            # Look for any .pdf file that isn't a chrome temp file
            temp_files = [f for f in os.listdir(temp_download_dir) if f.endswith('.pdf') and not f.endswith('.crdownload')]
            if temp_files:
                # Assume the first one is our file
                downloaded_file_path = os.path.join(temp_download_dir, temp_files[0])
        
        if not downloaded_file_path:
            raise Exception("Download of 'Diário Oficial' timed out or failed.")

        # Now you can extract the date or perform any other actions on the temp file
        diario_date = extract_diario_date(downloaded_file_path)
        
    except Exception as e:
        logging.error(f"Error downloading 'Diário Oficial' for process {process_number}: {str(e)}")
        diario_date = None # Ensure it returns None on failure
    # finally:
    #     # --- Cleanup ---
    #     try:
    #         shutil.rmtree(temp_download_dir)
    #     except Exception as e:
    #         logging.error(f"Failed to remove temporary directory {temp_download_dir}. Error: {e}")
            
    return diario_date, temp_download_dir