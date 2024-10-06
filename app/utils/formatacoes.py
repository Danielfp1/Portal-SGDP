from datetime import datetime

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