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
    # 'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc2MjE5NTI0OCwianRpIjoiNDAwZmVjMzktNmZhNC00N2Y0LWE5MmQtN2I4NjRjZWQ5MTI5IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjA2My40MzEuNjExLTcxIiwibmJmIjoxNzYyMTk1MjQ4LCJjc3JmIjoiNzdlM2JjZGQtNWE5MC00YzAwLTg2NzItMzY3ZDdhYWYzZWEzIn0.6uZ1R-WnzJCE3KKC4OwAQ5quiAh9OHm0w9R44ZEg2do'  # é setado automaticamente durante o login
    })