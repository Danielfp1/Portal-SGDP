from datetime import datetime, timedelta

from flask_login import current_user

from app.config.db import db
from app.models.Atendimento import Atendimento
from app.models.AtendimentoCoordenacaoRegional import AtendimentoCoordenacaoRegional
from app.models.CoordenacaoRegional import CoordenacaoRegional

def get_atendimentos_by_servidor(servidor_id):
    """
    Retorna a lista de atendimentos de um servidor específico.

    Args:
        servidor_id (int): O ID do servidor logado.

    Returns:
        list: Lista de dicionários contendo os atendimentos.
    """
    atendimentos = Atendimento.query.filter(Atendimento.servidor_id == servidor_id).all()

    return [
        {
            "id": atendimento.id,
            "data": atendimento.data_atendimento.strftime("%d/%m/%Y"),
            "hora": atendimento.data_atendimento.strftime("%H:%M"),
            "descricao": atendimento.descricao
        }
        for atendimento in atendimentos
    ]


def cancelar_atendimento_service(id: int):
    """
    Cancela um atendimento, verificando se pertence ao servidor logado.

    Args:
        id (int): ID do atendimento.

    Returns:
        dict: Resultado da operação com status e mensagem.
    """
    # Recupera o atendimento a ser cancelado
    atendimento = Atendimento.query.get(id)

    # Verifica se o atendimento existe
    if not atendimento:
        return {"status": "error", "message": "Atendimento não encontrado."}

    # Verifica se o atendimento pertence ao servidor logado
    if atendimento.servidor_id != current_user.id:
        return {"status": "error", "message": "Erro ao cancelar atendimento."}

    # Deleta o atendimento
    try:
        db.session.delete(atendimento)
        db.session.commit()
        return {"status": "success", "message": "Atendimento cancelado."}
    except Exception as e:
        db.session.rollback()
        return {"status": "error", "message": "Erro ao cancelar atendimento."}
    
    
def valida_coordenacao_regional(coordenacao_regional_id: str | int) -> bool:
    """
    Função para validar se uma coordenação regional existe.

    Args:
        coordenacao_regional_id (str | int): ID da coordenação regional.

    Returns:
        bool: True se a coordenação regional existir, False caso contrário.
    """

    # Garante que o ID é um inteiro
    coordenacao_regional_id = int(coordenacao_regional_id)

    # Verifica se a coordenação regional existe
    return CoordenacaoRegional.query.filter(CoordenacaoRegional.id == coordenacao_regional_id).first() is not None


def get_vagas_por_coordenacao_regional() -> list:
    """
    Função para verificar os próximos horários disponíveis por coordenação regional para atendimento.

    Returns:
        list: Lista de dicionários contendo horários disponíveis, onde cada dicionário tem a seguinte estrutura:
            - id (str): Identificador do atendimento.
            - nome (str): Nome do atendimento.
            - horarios (list): Lista de horários disponíveis, onde cada horário é representado por um dicionário com as seguintes chaves:
                - coordenacao_regional_id (int): ID da coordenação regional.
                - data (str): Data do atendimento.
                - horario (str): Horário do atendimento.
                - vagas (int): Número de vagas disponíveis.
    """

    try:
        # Recupera todas as coordenações regionais
        coordenacoes_regionais = CoordenacaoRegional.query.all()

        # Recupera todos os horários de atendimento da coordenação regional e as vagas por horário
        horarios = AtendimentoCoordenacaoRegional.query.all()

        # Verifica os horários já ocupados
        atendimentos_marcados = Atendimento.query.all()
    except:
        return []

    # Inicializa a lista de dias úteis
    horarios_disponiveis = []

    # Define a data inicial como a data atual
    data_atual = datetime.now()

    # Define o número de dias a serem considerados
    dias_restantes = 60

    # Loop para encontrar os próximos 60 dias
    while dias_restantes > 0:
        # Incrementa a data atual em um dia
        data_atual += timedelta(days=1)

        # Decrementa o número de dias restantes
        dias_restantes -= 1

        # Verifica se a data atual é um dia útil (segunda a sexta-feira)
        if data_atual.weekday() < 5:

            # Adiciona os horários disponíveis de cada dia nos horários disponíveis
            for horario in horarios:

                # Adiciona a data atual à lista de dias úteis
                horarios_disponiveis.append({"coordenacao_regional_id": horario.coordenacao_regional_id,
                                            "data": data_atual.strftime('%d/%m/%Y'), 
                                            "horario": horario.horario.strftime('%H:%M'), 
                                            "vagas": horario.vagas})

    # Remove os horários já ocupados
    for atendimento_marcado in atendimentos_marcados:

        # Conta as vagas restantes para o horário ocupado
        for horario_disponivel in horarios_disponiveis:

            # Verifica se estão na mesma coordenacao regional
            if horario_disponivel["coordenacao_regional_id"] != atendimento_marcado.coordenacao_regional_id:
                continue

            # Se a data e o horário estiverem ocupados, decrementa uma vaga
            if horario_disponivel["data"] == atendimento_marcado.data_atendimento.strftime('%d/%m/%Y') and horario_disponivel["horario"] == atendimento_marcado.data_atendimento.strftime('%H:%M'):
                horario_disponivel["vagas"] -= 1

    # Formata as coordenações regionais em formato JSON
    coordenacoes_regionais = [{"id": coordenacao_regional.id, "nome": coordenacao_regional.nome, "horarios": [horario_disponivel for horario_disponivel in horarios_disponiveis if horario_disponivel["coordenacao_regional_id"] == coordenacao_regional.id]} for coordenacao_regional in coordenacoes_regionais]

    return coordenacoes_regionais


def checa_se_ha_vagas_disponiveis(coordenacao_regional_id: str | int, data: str, hora: str) -> bool:
    """
    Função para verificar se ainda há vagas disponíveis para um horário de atendimento.

    Args:
        coordenacao_regional_id (str | int): ID da coordenação regional.
        data (str): Data do atendimento.
        hora (str): Horário do atendimento.

    Returns:
        bool: True se houverem vagas disponíveis, False caso contrário.
    """

    # Obtem a relação de vagas por coordenação regional
    vagas_por_coordenacao = get_vagas_por_coordenacao_regional()

    # Encontra a coordenação regional desejada
    coordenacao = [coordenacao for coordenacao in vagas_por_coordenacao if coordenacao["id"] == int(coordenacao_regional_id)]

    # Verifica se a coordenação regional foi encontrada
    if not coordenacao:
        return False
    
    # Obtem os horários disponíveis para a coordenação regional
    vagas_coordenacao = coordenacao[0]["horarios"]

    # Verifica se o horário desejado está disponível
    horarios = [horario for horario in vagas_coordenacao if horario["data"] == data and horario["horario"] == hora]

    # Verifica se o horário foi encontrado
    if not horarios:
        return False
    
    # Obtem o horário desejado
    horario = horarios[0]
    
    # Verifica se há vagas disponíveis
    return horario["vagas"] > 0


def create_atendimento(servidor_id: int | str, coordenacao_regional_id: int | str, data_atendimento: datetime, descricao: str):
    """
    Função para criar um novo atendimento.

    Args:
        servidor_id (int | str): ID do servidor.
        coordenacao_regional_id (int | str): ID da coordenação regional.
        data_atendimento (datetime): Data e hora do atendimento.
        descricao (str): Descrição do atendimento.

    Returns:
        bool: True se o atendimento foi criado com sucesso, False caso contrário.
    """

    atendimento = Atendimento(
        servidor_id=servidor_id,
        coordenacao_regional_id=coordenacao_regional_id,
        data_atendimento=data_atendimento,
        descricao=descricao,
        status='Pendente'
    )
    
    try:
        db.session.add(atendimento)
        db.session.commit()
        return True
    except:
        db.session.rollback()
        return False