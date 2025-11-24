# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from unicodedata import normalize
import re

# Imports de terceiros

# Imports locais

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

mes_para_numero = {
    "JANEIRO": 1,
    "FEVEREIRO": 2,
    "MARÇO": 3,
    "ABRIL": 4,
    "MAIO": 5,
    "JUNHO": 6,
    "JULHO": 7,
    "AGOSTO": 8,
    "SETEMBRO": 9,
    "OUTUBRO": 10,
    "NOVEMBRO": 11,
    "DEZEMBRO": 12
}

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def formatar_cpf(cpf: str) -> str:
    """
    Formata o CPF para o padrão 999.999.999-99.

    Args:
        cpf (str): CPF a ser formatado.

    Returns:
        str: CPF formatado.
    """

    # Remove todos os caracteres não numéricos do CPF
    cpf = ''.join(filter(str.isdigit, cpf))
    
    # Preenche o CPF com zeros à esquerda até ter 11 dígitos
    cpf = cpf.zfill(11)
    
    # Formata o CPF no padrão 999.999.999-99
    cpf = f'{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}'
    
    # Retorna o CPF formatado
    return cpf


def mascarar_cpf(cpf: str) -> str:
    """
    Mascarar o CPF, deixando visíveis apenas os três últimos dígitos.

    Args:
        cpf (str): CPF a ser mascarado.
    Returns:
        str: CPF mascarado.
    """
    
    # Formata o CPF corretamente
    cpf_formatado = formatar_cpf(cpf)
    
    # Mascara o CPF
    cpf_mascarado = f'{cpf_formatado[:3]}.***.***-{cpf_formatado[-2:]}'
    
    # Retorna o CPF mascarado
    return cpf_mascarado


def formatar_cpf_como_numero(cpf: str) -> int:
    """
    Formata o CPF para o padrão numérico 99999999999.

    Args:
        cpf (str): CPF a ser formatado.

    Returns:
        int: CPF formatado como número.
    """

    # Remove todos os caracteres não numéricos do CPF
    cpf = ''.join(filter(str.isdigit, cpf))
    
    # Converte o CPF para inteiro
    cpf = int(cpf)
    
    # Retorna o CPF formatado como número
    return cpf


def formatar_em_timestamp(data: str, hora: str) -> datetime:
    """
    Formata a data e hora em um objeto datetime.

    Args:
        data (str): Data no formato dd/mm/aaaa.
        hora (str): Hora no formato hh:mm.

    Returns:
        datetime: Objeto datetime com a data e hora formatadas.
    
    Raises:
        ValueError: Se a data ou hora estiverem mal formatadas.
    """
    
    # Tenta formatar a data e hora em um objeto datetime
    try:
        data = datetime.strptime(f'{data} {hora}', '%d/%m/%Y %H:%M')
        return data
    except ValueError:
        return None
    

def formatar_nome_sistema(nome: str):
    """
    Remove os caracteres especiais, troca espaços por underline e coloca as letras minúsculas e adiciona sistema.

    Exemplo:
        "Banco de Dados" -> "sistema_de_atualizacao_do_banco"
        "Férias" -> "sistema_ferias"

    Args:
        nome (str): Nome a ser formatado.

    Returns:
        str: Nome formatado.
    """

   # Separa acentos dos caracteres
    nome = normalize('NFKD', nome)

    # Remove acentos, mantendo apenas caracteres ASCII
    nome = nome.encode('ascii', errors='ignore').decode('utf-8')

    # Substitui espaços por underlines
    nome = nome.replace(' ', '_')

    # Remove outros caracteres especiais (mantém letras, números e underlines)
    nome = re.sub(r'[^\w\s]', '', nome)

    # Coloca tudo em minúsculas
    nome = nome.lower()

    return nome


def remover_caracteres_especiais(nome: str):
    """
    Remove os caracteres especiais e coloca as letras minúsculas e adiciona sistema.

    Exemplo:
        "Férias" -> "Ferias"

    Args:
        nome (str): Nome a ser formatado.

    Returns:
        str: Nome formatado.
    """

   # Separa acentos dos caracteres
    nome = normalize('NFKD', nome)

    # Remove acentos, mantendo apenas caracteres ASCII
    nome = nome.encode('ascii', errors='ignore').decode('utf-8')

    # Remove outros caracteres especiais (mantém letras, números e underlines)
    nome = re.sub(r'[^\w\s]', '', nome)

    return nome


def formatar_data_referencia(codigo: str):
    """
    Converte uma string no formato Myyyy ou MMyyyy (ex: '42025') para formato por extenso: 'mês/ANO' (ex: 'abril/2025')

    Args:
        codigo: String no formato MMyyyy (1 ou 2 dígitos para mês)

    Returns:
        formato_extenso: String no formato "mês_por_extenso/AAAA" 

    Exemplos:
        >>> formatar_mes_ano('42025')
        ('04/2025', 'abril/2025')
        
        >>> formatar_mes_ano('22023')
        ('02/2023', 'fevereiro/2023')
    """
    MESES = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril",
    5: "maio", 6: "junho", 7: "julho", 8: "agosto",
    9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
    }
    
    # Extrai mês e ano da string
    if len(codigo) == 5:  # Formato 1 dígito para mês (MMyyy)
        mes = int(codigo[0])
        ano = int(codigo[1:5])
    elif len(codigo) == 6:  # Formato 2 dígitos para mês (MMyyyy)
        mes = int(codigo[:2])
        ano = int(codigo[2:6])
    else:
        raise ValueError("Formato inválido. Use Myyyy (5 caracteres) ou MMyyyy (6 caracteres)")

    # Validações
    if not (1 <= mes <= 12):
        raise ValueError("Mês inválido (deve ser entre 1 e 12)")

    if ano < 1000:  # Ano mínimo razoável
        raise ValueError("Ano inválido")

    formato_extenso = f"{MESES[mes]}-{ano}"  # abril-2025

    return formato_extenso


def convert_datetimes(obj):
    """
    Converte objetos datetime em strings ISO 8601 dentro de estruturas de dados aninhadas.
    """
    
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, date):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: convert_datetimes(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_datetimes(v) for v in obj]
    return obj