from app.models.Servidor import Servidor

from app.utils.formatacoes import formatar_cpf

def get_servidor(cpf: str):
    """
    Função para buscar um servidor pelo CPF.

    Args:
        cpf (str): CPF do servidor.

    Returns:
        dict: Dicionário com status e mensagem.
    """

    # Formatar CPF
    cpf = formatar_cpf(cpf)

    # Buscar servidor pelo CPF
    servidor = Servidor.query.filter(Servidor.cpf == cpf).first()

    # Verifica se o servidor foi encontrado
    if not servidor:
        return {"status": "error", "message": "Servidor não encontrado.", "servidor": None}

    # Verifica se possui os dados pessoais preenchidos
    if not servidor.data_nascimento or not servidor.nome_mae:
        return {"status": "error", "message": "Dados pessoais não encontrados na folha de pagamento.", servidor: None}

    # Retorna os dados formatados
    servidor.data_nascimento = servidor.data_nascimento.strftime('%d/%m/%Y')
    servidor.nome_mae = servidor.nome_mae.upper()

    return {"status": "success", "mensagem": "Servidor encontrado.", "servidor": servidor}