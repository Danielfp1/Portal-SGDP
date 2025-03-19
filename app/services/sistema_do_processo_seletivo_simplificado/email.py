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

def encaminhar_email_convocacao(destinatario, inscricao, nome_candidato, cre, municipio, classificacao, inicio, fim, anexos=None):
    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'  # Substitua pelo servidor SMTP do seu provedor
    SMTP_PORT = 587  # Porta para TLS
    EMAIL = 'pss.seduc.go@gmail.com'  # Seu email
    SENHA = 'inod syot cdus xrhb'  # Sua senha
    edital_link = "https://www.selecao.go.gov.br/edital/edital-0202024seadseduc_processo-seletivo-simplificado_secretaria-da-educacao%7C71"
    link_seduc = "https://site.educacao.go.gov.br/"
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    # Cria a mensagem de email
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"Convocação para Posse - PSS 020/2024"

    # Corpo do email em HTML
    email_html = f'''
    <html>
    <body>
        <p>Prezado candidato habilitado (PSS Edital 020/2024 – SEAD/SEDUC):</p>
        <p>Pelo presente, informamos que consta publicação no site da seduc, <a href="{link_seduc}">{link_seduc}</a>, {inicio}, sua convocação para assumir vaga de professor junto à Secretaria de Estado da Educação - Seduc, em regime de contrato temporário, consoante o que dispõe a Lei Estadual nº 20.918/2020.</p>
        
        <p>Solicitamos que se atente a todas as informações prestadas no <a href="{edital_link}"><b>Edital 020/2024 - SEAD/SEDUC - RETIFICAÇÃO (Versão 003) DO PROCESSO SELETIVO SIMPLIFICADO - SECRETARIA DA EDUCACAO</b></a>, e compareça à CRE no prazo estipulado no Edital do Certame.</p>
        
        <p><b>CANDIDATO:</b> {nome_candidato}<br>
        <b>INSCRIÇÃO:</b> {inscricao}<br>
        <b>COORDENAÇÃO:</b> {cre}<br>
        <b>MUNICÍPIO/REGIÃO:</b> {municipio}<br>
        <b>CLASSIFICAÇÃO:</b> {classificacao}<br>
        <b>INICIO:</b> {inicio}<br>
        <b>FIM:</b> {fim} 18:00:00</p>
        
        <p style="color: red; font-weight: bold;">GENTILEZA, NÃO RESPONDER ESTE EMAIL.</p>
        
        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''

    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email (se houver)
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(
                img.read(),
                maintype='image',
                subtype='jpeg',
                cid='imagem_final'
            )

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
            
            return{"status": "success", "message": f"Email encaminhado com sucesso para {destinatario}!"}

    except Exception as e:

        return{"status": "error", "message": f"Erro ao encaminhar o email: {e}"}

# # Encaminhamento teste
# destinatario = "samuelcostta2306@gmail.com"
# assunto = ""
# conteudo_original = """
# De: SEDUC
# Para: Samuel
# Assunto: Teste para encaminhamento de email
# Como você pode ver está funcionando perfeito.
# """
# encaminhar_email(destinatario, assunto, conteudo_original)