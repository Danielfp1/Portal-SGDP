# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import smtplib
import os
from email.message import EmailMessage
from datetime import datetime

# Imports de terceiros

# Imports locais
from app.utils.exceptions import ErroEncaminharEmail

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def encaminhar_email(email, app_key, destinatario, assunto, html, anexos=None):
    """
    Função para encaminhar email com anexos.

    Parâmetros:
        email (str): Email do remetente.
        app_key (str): Senha do email do remetente.
        destinatario (str): Email do destinatário.
        assunto (str): Assunto do email.
        html (str): Corpo do email em HTML.
        anexos (list): Lista de arquivos para anexar ao email.

    Retorno:
        dict: Dicionário com status e mensagem de retorno.
    """

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587

    # Cria a mensagem de email
    msg = EmailMessage()
    msg['From'] = email
    msg['To'] = destinatario
    msg['Subject'] = assunto
    msg.add_alternative(html, subtype='html')

    # Anexar arquivos (se houver)
    if anexos:
        for arquivo in anexos:
            with open(arquivo, 'rb') as f:
                file_data = f.read()
                file_name = arquivo.split('/')[-1]
                msg.add_attachment(file_data, maintype='application', subtype='octet-stream', filename=file_name)

    # Envia o email
    try:

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()  # Ativa criptografia TLS
            server.login(email, app_key)
            server.send_message(msg)
            return{"status": "success", "message": f"Email encaminhado com sucesso para {destinatario}!"}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")


def testar_conexao_smtp(email, app_key):
    """
    Função para verificar se a máquina está liberada pela TI para o envio de e-mails via SMTP.

    Parâmetros:
        email (str): Email do remetente.
        app_key (str): Senha do email do remetente.

    Retorno:
        dict: Dicionário com status e mensagem de retorno.
    """

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587

    # Testa a conexão com o servidor SMTP
    try:

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()  # Ativa criptografia TLS
            server.login(email, app_key)
            return{"status": "success", "message": "Email conectado com sucesso!"}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: Servidor não tem permissão para enviar e-mails.")