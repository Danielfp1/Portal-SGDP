# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import requests

# Imports de terceiros

# Imports locais

# =================================================================================================================================================================
# Variáveis
# =================================================================================================================================================================

requests_session = requests.Session()
requests_session.headers.update({
    'Content-Type': 'application/json',
    # 'Authorization': 'Bearer ' + "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc3MTg3MTAwMCwianRpIjoiZWM5MzgxOTItMWNiYS00MmI0LTllYmUtYzEwNGNlMWNjNThkIiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjA1Mi4zMDAuNjYxLTY0IiwibmJmIjoxNzcxODcxMDAwLCJjc3JmIjoiYTY4OGRmNzYtZGRjYS00YmJlLWE5ODAtOTViNDU1MGI1OTQ2In0.U75XWgucXhBUPD-B6H86beVSJrXW7yTR51iomCmFdSY" # Setado automaticamente durante o login
    })