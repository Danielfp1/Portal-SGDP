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
from app.config.requests import requests_session

################################################################################################################################################################################################
# Funções
################################################################################################################################################################################################

def encaminhar_email_convocacao(destinatario, inscricao, nome_candidato, cre, municipio, disciplina, classificacao, modalidade, dia, inicio, link, link_pagina_convocacao):
    
    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    edital_link = "https://www.selecao.go.gov.br/edital/edital-0202024seadseduc_processo-seletivo-simplificado_secretaria-da-educacao%7C71"
    link_seduc = "https://goias.gov.br/educacao/processos-seletivos-simplificados-com-inscricoes-abertas/"
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    dataInicio =  datetime.strptime(dia, "%Y-%m-%d").strftime("%d/%m/%Y")
    
    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, CONVOCA para a 2ª fase do Processo Seletivo Simplificado, o candidato <b>{nome_candidato}</b>, inscrição n.º <b>{inscricao}</b>, classificado em <b>{classificacao} - {modalidade}</b>, disciplina <b>{disciplina}</b>, município <b>{municipio}</b>, Coordenação Regional de Educação de <b>{cre}</b>, visando cumprimento do item 10, do <a href="{edital_link}" target="_blank">Edital n.º 020/2024</a>.
        Sendo assim, convoca o candidato acima, a comparecer à entrevista on-line, por intermédio de acesso ao link <a href="{link}" target="_blank">{link}</a>, a ser realizada no dia <b>{dataInicio}</b>, às <b>{inicio}</b>.
        </p>
        
        <p>Você também pode visualizar sua <a href="{link_pagina_convocacao}" target="_blank">convocação</a> no site oficial.</p>

        <p>O candidato deverá acessar o link com 10 minutos de antecedência, com microfone e câmera ligados.</p>

        <p>Em anexo, seguem dois documentos: um para formalizar a desistência do processo seletivo e outro para informar afastamento por licença médica. Caso opte por preencher um desses documentos, favor responder este email com o documento em anexo.</p>
        
        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexa arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_afin(destinatario, processo, dia, inicio, link, nome_candidato):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    dataInicio =  datetime.strptime(dia, "%Y-%m-%d").strftime("%d/%m/%Y")

    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>  
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>Foi convocado o candidato {nome_candidato} para a 2ª fase do Processo Seletivo Simplificado referente ao Processo SEI <b>{processo}</b>.</p>

        <p><b>Data:</b> {dataInicio}<br>
        <b>Horário de Início:</b> {inicio}<br>
        <b>Acesso à Reunião:</b> <a href="{link}">{link}</a></p>

        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexar arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
            return{"status": "success", "message": f"Email encaminhado com sucesso."}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")



def encaminhar_email_convocacao_alterado(destinatario, inscricao, nome_candidato, cre, municipio, disciplina, classificacao, modalidade, dia, inicio, link, link_pagina_convocacao):
    
    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    edital_link = "https://www.selecao.go.gov.br/edital/edital-0202024seadseduc_processo-seletivo-simplificado_secretaria-da-educacao%7C71"
    link_seduc = "https://goias.gov.br/educacao/processos-seletivos-simplificados-com-inscricoes-abertas/"
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    dataInicio =  datetime.strptime(dia, "%Y-%m-%d").strftime("%d/%m/%Y")
    
    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, CONVOCA para a 2ª fase do Processo Seletivo Simplificado, o candidato <b>{nome_candidato}</b>, inscrição n.º <b>{inscricao}</b>, classificado em <b>{classificacao} - {modalidade}</b>, disciplina <b>{disciplina}</b>, município <b>{municipio}</b>, Coordenação Regional de Educação de <b>{cre}</b>, visando cumprimento do item 10, do <a href="{edital_link}" target="_blank">Edital n.º 020/2024</a>.
        Sendo assim, convoca o candidato acima, a comparecer na sede da Coordenação Regional de Educação do seu município, a ser realizada no dia <b>{dataInicio}</b>, às <b>{inicio}</b>.
        </p>
        
        <p>Você também pode visualizar sua <a href="{link_pagina_convocacao}" target="_blank">convocação</a> no site oficial.</p>

        <p>Apesar da convocação mencionar a entrevista on-line, essa etapa final acontecerá <b>presencialmente</b>. Os candidatos que não puderem comparecer na CRE deverão <b>imediatamente</b> entrar em contato por meio dos contatos disponíveis no <a href="https://goias.gov.br/educacao/coordenacoes-regionais/">site da SEDUC</a>.</p>

        <p>Ressaltamos que esta medida é excepcional, adotada para garantir a finalização do processo seletivo em tempo hábil para a inclusão dos aprovados na folha de pagamento de junho/2025.</p>

        <p>Em anexo, seguem dois documentos: um para formalizar a desistência do processo seletivo e outro para informar afastamento por licença médica. Caso opte por preencher um desses documentos, favor responder este email com o documento em anexo.</p>
        
        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexa arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_afin_alterado(destinatario, processo, dia, inicio, link, nome_candidato):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    dataInicio =  datetime.strptime(dia, "%Y-%m-%d").strftime("%d/%m/%Y")

    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>  
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>Foi convocado o candidato {nome_candidato} para a 2ª fase do Processo Seletivo Simplificado referente ao Processo SEI <b>{processo}</b>.</p>

        <p><b>Data:</b> {dataInicio}<br>
        <b>Horário de Início:</b> {inicio}<br>
        <b>Acesso à Reunião:</b>A entrevista ocorrerá, excepcionalmente, de forma presencial na CRE. Os candidatos que não puderem comparecer na CRE deverão <b>imediatamente</b> entrar em contato por meio dos contatos disponíveis no <a href="https://goias.gov.br/educacao/coordenacoes-regionais/">site da SEDUC</a>.</p>

        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexar arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
            return{"status": "success", "message": f"Email encaminhado com sucesso."}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_convocacao_interprete(destinatario, inscricao, nome_candidato, cre, municipio, disciplina, classificacao, modalidade, link_pagina_convocacao):
    
    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    edital_link = "https://www.selecao.go.gov.br/edital/edital-0202024seadseduc_processo-seletivo-simplificado_secretaria-da-educacao%7C71"
    link_seduc = "https://goias.gov.br/educacao/processos-seletivos-simplificados-com-inscricoes-abertas/"
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"
    
    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, CONVOCA para a 2ª fase do Processo Seletivo Simplificado, o candidato <b>{nome_candidato}</b>, inscrição n.º <b>{inscricao}</b>, classificado em <b>{classificacao} - {modalidade}</b>, disciplina <b>{disciplina}</b>, município <b>{municipio}</b>, Coordenação Regional de Educação de <b>{cre}</b>, visando cumprimento do item 10, do <a href="{edital_link}" target="_blank">Edital n.º 020/2024</a>.
        Sendo assim, convoca o candidato acima, a entrar em contato com o NAS (Núcleo de Capacitação de Profissionais da Educação e de Atendimento às Pessoas com Surdez) pelo endereço de e-mail <a href="mailto:casgoiania@seduc.go.gov.br">casgoiania@seduc.go.gov.br</a> para marcar a data e horário da entrevista.
        </p>
        
        <p>Você também pode visualizar sua <a href="{link_pagina_convocacao}" target="_blank">convocação</a> no site oficial.</p>

        <p>Em anexo, seguem dois documentos: um para formalizar a desistência do processo seletivo e outro para informar afastamento por licença médica. Caso opte por preencher um desses documentos, favor responder este email com o documento em anexo.</p>
        
        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexa arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_afin_interprete(destinatario, processo, nome_candidato):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    edital_link = "https://www.selecao.go.gov.br/edital/edital-0202024seadseduc_processo-seletivo-simplificado_secretaria-da-educacao%7C71"
    link_seduc = "https://goias.gov.br/educacao/processos-seletivos-simplificados-com-inscricoes-abertas/"
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"

    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = destinatario
    msg['Subject'] = f"2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024"
    email_html = f'''
    <html>
    <body>  
        <p>2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</p>
        <p>Foi convocado o candidato {nome_candidato} para a 2ª fase do Processo Seletivo Simplificado referente ao Processo SEI <b>{processo}</b>.</p>

        <p>Por se tratar de um intérprete de libras, o candidato deverá entrar em contato com o NAS (Núcleo de Capacitação de Profissionais da Educação e de Atendimento às Pessoas com Surdez) pelo endereço de e-mail <a href="mailto:casgoiania@seduc.go.gov.br">casgoiania@seduc.go.gov.br</a> para marcar a data e horário da entrevista.</p>

        <p>Não havendo nada mais a informar, encerro o expediente.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexar arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
            return{"status": "success", "message": f"Email encaminhado com sucesso."}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_aprovacao(email_afin, email_candidato, nome_candidato, inscricao):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"

    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = email_afin +", " + email_candidato
    msg['Subject'] = f"DECLARAÇÃO DE APROVAÇÃO EM ENTREVISTA"
    email_html = f'''
    <html>
    <body>  
        <p style="text-align: center;"><b>DECLARAÇÃO DE APROVAÇÃO EM ENTREVISTA<b/></p>
        <p>Declaro, para os devidos fins, que o(a) candidato(a) <b>{nome_candidato}</b> inscrição n.º <b>{inscricao}</b> foi <b>aprovado(a)</b> na entrevista on-line realizada no âmbito do Processo Seletivo Simplificado – Edital nº 020/2024 – SEAD/SEDUC.</p>

        <p>O(a) candidato(a) compareceu na data agendada, demonstrou disponibilidade compatível com as necessidades da rede estadual de ensino, bem como compreensão e alinhamento às propostas pedagógicas da Secretaria de Estado da Educação.</p>

        <p>Diante disso, <b>solicitamos que compareça, no prazo de até 24 horas contados a partir da data de envio deste e-mail, à Coordenação Regional de Educação (CRE)</b> de seu município, para apresentar a documentação necessária, conforme os horários e unidade escolar estabelecidos por essa Coordenação e de acordo com o déficit atual.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexar arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
            return{"status": "success", "message": f"Email encaminhado com sucesso."}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")
    

def encaminhar_email_reprovacao(email_afin, email_candidato, nome_candidato, inscricao):

    # Configurações do servidor SMTP
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
    EMAIL=os.getenv("EMAIL_PSS")
    SENHA=os.getenv("EMAIL_PSS_KEY")
    imagem_path = "app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg" if os.getenv("AMBIENTE") == "DEV" else "_internal/app/services/sistema_do_processo_seletivo_simplificado/imagens/SGDP.jpg"

    # Dados do e-mail
    msg = EmailMessage()
    msg['From'] = "convocacaoprocessoseletivo@seduc.go.gov.br"
    msg['To'] = email_afin +", " + email_candidato
    msg['Subject'] = f"DECLARAÇÃO DE INAPTIDÃO EM ENTREVISTA"
    email_html = f'''
    <html>
    <body>  
        <p style="text-align: center;"><b>DECLARAÇÃO DE INAPTIDÃO EM ENTREVISTA<b/></p>
        <p>Declaro, para os devidos fins, que o(a) candidato(a) <b>{nome_candidato}</b> inscrição n.º <b>{inscricao}</b> foi considerado(a) inapto(a) na entrevista on-line realizada no âmbito do Processo Seletivo Simplificado – Edital nº 020/2024 – SEAD/SEDUC, pela(s) seguinte(s) razão(ões):</p>

        <p>– Não comparecimento à entrevista no dia e horário previamente agendados;<br>
        – Incompatibilidade de disponibilidade com a jornada exigida;<br>
        – Ausência de compreensão ou desalinhamento com as propostas pedagógicas da Secretaria de Estado da Educação.</p>

        <p>Considerando as disposições do item 10.2.2 do Edital, o(a) candidato(a) foi <b>eliminado(a)</b> do processo seletivo e não comporá o Banco de Habilitados.</p>

        <p>Atenciosamente,</p>
        <p><b>Superintendência de Gestão e Desenvolvimento de Pessoas</b><br>
        Secretaria de Estado da Educação de Goiás<br>
        (62) 3220 9587 | <a href="mailto:convocacaoprocessoseletivo@seduc.go.gov.br">convocacaoprocessoseletivo@seduc.go.gov.br</a></p>

        <img src="cid:imagem_final" alt="Imagem Final" width="600">
    </body>
    </html>
    '''
    msg.add_alternative(email_html, subtype='html')

    # Adicionar imagem embutida no corpo do email
    if imagem_path:
        with open(imagem_path, 'rb') as img:
            msg.get_payload()[0].add_related(img.read(), maintype='image', subtype='jpeg', cid='imagem_final')

    # Anexar arquivos
    anexos = ["app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"] if os.getenv("AMBIENTE") == "DEV" else ["_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_de_desistencia.pdf", "_internal/app/services/sistema_do_processo_seletivo_simplificado/documentos/declaracao_afastamento_provisorio.pdf"]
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
            return{"status": "success", "message": f"Email encaminhado com sucesso."}

    except Exception as e:
        raise ErroEncaminharEmail(f"Erro ao enviar email: {e}")