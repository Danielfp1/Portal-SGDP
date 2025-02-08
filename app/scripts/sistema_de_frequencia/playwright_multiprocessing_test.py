# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import time
from multiprocessing import Queue, Process
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import re
from playwright.sync_api import Playwright, sync_playwright, expect, Page
import openpyxl
import pandas as pd
from datetime import datetime

# Imports locais
from app.utils.multiprocessing_utils import criar_threads, criar_processos
from app.config.config import create_context

# =================================================================================================================================================================

# Script
# =================================================================================================================================================================


# Função para abrir uma página
def open_urls(urls, queue):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        for url in urls:
            try:
                response = page.goto(url)
                title = page.title()
                
                # Send structured data through the queue
                result = {
                    'url': url,
                    'status': response.status,
                    'title': title
                }
                queue.put(result)
                
                page.wait_for_timeout(1000)
                
            except Exception as e:
                queue.put({
                    'url': url,
                    'status': 'Error',
                    'title': str(e)
                })

        page.close()
        browser.close()

        return []

def result_writer(queue):
    # Create a list to store results
    results = []
    
    while True:
        try:
            result = queue.get(timeout=1)  # Wait up to 1 second for new data
            
            if result == "DONE":
                # Final save before exiting
                if results:
                    df = pd.DataFrame(results)
                    df.to_excel('url_visits.xlsx', index=False)
                break
                
            # Add timestamp to the result
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            results.append({
                'timestamp': timestamp,
                'url': result['url'],
                'status': result['status'],
                'title': result['title']
            })
            
            # Save every 5 seconds
            time.sleep(5)
            
        except queue.Empty:
            # No data available, but don't exit as more might come
            continue

if __name__ == '__main__':

    app = create_context()
    with app.app_context():

        # Lista de URLs
        list = ['https://playwright.dev/', 
                'https://playwright.dev/docs/intro', 
                'https://playwright.dev/docs/api/class-playwright', 
                'https://playwright.dev/docs/api/class-browser', 
                'https://playwright.dev/docs/api/class-page', 
                'https://playwright.dev/docs/api/class-frame', 
                'https://playwright.dev/docs/api/class-request', 
                'https://playwright.dev/docs/api/class-response', 
                'https://playwright.dev/docs/api/class-route', 
                'https://playwright.dev/docs/api/class-elementhandle', 
                'https://playwright.dev/docs/api/class-jsHandle', 
                'https://playwright.dev/docs/api/class-filechooser', 
                'https://playwright.dev/docs/api/class-accessibility', 
                'https://playwright.dev/docs/api/class-consolemessage', 
                'https://playwright.dev/docs/api/class-dialog', 
                'https://playwright.dev/docs/api/class-download', 
                'https://playwright.dev/docs/api/class-geolocation', 
                'https://playwright.dev/docs/api/class-touchscreen']
        
        # Divide a lista em pedaços
        chunk_size = len(list) // 3
        chunks = [list[i:i + chunk_size] for i in range(0, len(list), chunk_size)]
        
        # Cria o processo para escrever os resultados
        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue,))
        writer_process.start()

        # Cria processos para abrir as páginas
        processes = []
        for chunk in chunks:
            p = Process(target=open_urls, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Espera todos os processos terminarem
        for p in processes:
            p.join()
            
        # Envia uma mensagem para o processo de escrita para terminar
        result_queue.put("DONE")
        writer_process.join()