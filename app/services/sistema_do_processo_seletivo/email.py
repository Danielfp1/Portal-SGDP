import smtplib
from email.message import EmailMessage


def encaminhar_email(destinatario, assunto, conteudo_original, anexos=None):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'  # Substitua pelo servidor SMTP do seu provedor
    SMTP_PORT = 587  # Porta para TLS
    EMAIL = 'pss.seduc.go@gmail.com'  # Seu email
    SENHA = 'inod syot cdus xrhb'  # Sua senha

    # Cria a mensagem de email
    msg = EmailMessage()
    msg['From'] = EMAIL
    msg['To'] = destinatario
    msg['Subject'] = f"Fwd: {assunto}"  # Prefixo indicando encaminhamento

    # Corpo do email (inclui o conteúdo original como referência)
    msg.set_content(f"""
    Olá,

    Estou encaminhando o seguinte email:

    {conteudo_original}

    Atenciosamente,
    {EMAIL}
    """)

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
            server.login(EMAIL, SENHA)
            server.send_message(msg)
            print(f"Email encaminhado com sucesso para {destinatario}!")

    except Exception as e:

        print(f"Erro ao enviar email: {e}")

# Encaminhamento teste
destinatario = "samuelcostta2306@gmail.com"
assunto = "Este email foi encminhado pelo python"
conteudo_original = """
De: SEDUC
Para: Samuel
Assunto: Teste para encaminhamento de email
Como você pode ver está funcionando perfeito.
"""
encaminhar_email(destinatario, assunto, conteudo_original)