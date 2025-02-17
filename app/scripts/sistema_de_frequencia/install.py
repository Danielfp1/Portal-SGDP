# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import subprocess
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import re
from playwright.sync_api import Playwright, sync_playwright, expect, Page

# Imports locais

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


def check_chromium_installed() -> bool:
    """Check if Chromium browser is installed via playwright."""
    try:
        result = subprocess.run(
            ['playwright', 'browser-versions'],
            capture_output=True,
            text=True
        )
        return 'chromium' in result.stdout.lower()
    except FileNotFoundError:
        return False
    
    
def install_chromium() -> None:
    """Install Chromium browser via playwright."""
    try:
        subprocess.run(
            ['playwright', 'install', 'chromium'],
            check=True
        )
    except subprocess.CalledProcessError as e:
        print(f'Error: {e}')
        sys.exit(1)
    