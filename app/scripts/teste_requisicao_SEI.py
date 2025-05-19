import requests 

def requisicao_incluir_despacho(token, processo, nome_do_candidato, assunto, corpo_do_texto, assinatura):
    response = requests.post('https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento', json={
        "IdUnidade": 15916,
        "Documento": {
            "IdProcedimento": processo,
            "Tipo": "G",
            "ProtocoloProcedimento": None,
            "IdSerie": 291,
            "Numero": None,
            "NomeArvore": None,
            "DinValor": None,
            "Data": None,
            "Descricao": "descricao teste documento",
            "IdTipoConferencia": None,
            "SinArquivamento": None,
            "Remetente": None,
            "Interessados":  [
                {"Nome": nome_do_candidato}
            ],
            "Destinatarios": None,
            "Observacao": None,
            "NomeArquivo": None,
            "NivelAcesso": None,
            "IdHipoteseLegal": None,
            "ConteudoSecoes": [
                {"Nome": 'Endereçamento-assunto', 'Conteudo': assunto},
                {"Nome": 'Corpo do Texto', 'Conteudo': corpo_do_texto},
                {"Nome": 'Data do Documento', 'Conteudo': ''},
                {"Nome": 'Nome e cargo/função do servidor', 'Conteudo': assinatura}
            ]
        }
    }, headers={'Authorization': f'Bearer {token}'})
    return response

def requisicao_incluir_termo_de_efetivo_exercicio_professor(token, processo, nome_do_candidato, corpo_do_texto):
    response = requests.post('https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento', json={
        "IdUnidade": 15916,
        "Documento": {
            "IdProcedimento": processo,
            "Tipo": "G",
            "ProtocoloProcedimento": None,
            "IdSerie": 13979,
            "Numero": None,
            "NomeArvore": None,
            "DinValor": None,
            "Data": None,
            "Descricao": "descricao teste documento",
            "IdTipoConferencia": None,
            "SinArquivamento": None,
            "Remetente": None,
            "Interessados":  [
                {"Nome": nome_do_candidato}
            ],
            "Destinatarios": None,
            "Observacao": None,
            "NomeArquivo": None,
            "NivelAcesso": None,
            "IdHipoteseLegal": None,
            "ConteudoSecoes": [
                {"Nome": 'Corpo do Texto', 'Conteudo': corpo_do_texto}
            ]
        }
    }, headers={'Authorization': f'Bearer {token}'})
    return response

        
def requisicao_login(usuario, senha):
    response = requests.post('https://sgdp.dev.educacao.go.gov.br/api/login_api/autenticacao',
                             json={
                                 "username": usuario,
                                 "password": senha
                                }
                            )
    return response

if __name__ == "__main__":
    token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc0NzQxOTQwNywianRpIjoiMDQ1ZTIwNTYtYTk2ZS00NjM5LWFkNDgtMjBlZWUyOGI5NjExIiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjAyMy43OTguODMxLTMwIiwibmJmIjoxNzQ3NDE5NDA3LCJjc3JmIjoiYjJlZWY1NjUtYmIyYS00M2U0LTliMmYtMmY4ZmMyM2E3N2M3In0.vOmDkonvqSVulu7p9PXcOb0zPK5r2dX6jKKDbJAHG4c'
    response = requisicao_login("02379883130", "enzo3000")
    
    #1o despacho
    #assunto = '<p class="Texto_Alinhado_Esquerda"><b> Assunto: Validação de Diploma/Concurso Público </b></p>'
    #corpo_do_texto = '<p class="Texto_Justificado_Recuo_Primeira_Linha">Tratam-se os presentes autos de ordem de <b>@Nome_Candidato@</b>, inscrito (a) no CPF sob o n.º <b>@CPF@</b>, haja vista nomeação no concurso público, regido pelo Edital nº 007/2022, de 15 de julho de 2022.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Por esta razão, o Governo do Estado de Goiás, fundamentado na Lei nº 20.756, de 28 de janeiro de 2020, considerando previsão financeira conforme Anexo III da Lei nº 21.064, de 21 de julho de 2021, tornou pública a convocação, contendo o cronograma de nomeação e procedimentos de posse e exercício dos candidatos aprovados no concurso público, para preenchimento de vagas no cargo de Professor III.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Assim, o(a) requerente fora nomeado(a) pelo Edital de Convocação Nº 001/2024, publicado no Diário Oficial nº 24.256, de 02 de abril de 2024, para exercer, em caráter efetivo, cargo de Professor-III.</p>@INDIGENA_OU_QUILOMBOLA@ <p class="Texto_Justificado_Recuo_Primeira_Linha">Sequencialmente, compulsando a documentação constante nos autos, nota-se que o(a) requerente apresentou Certificado de Graduação em <a href="@LINK_CURSO@" style="text-decoration: underline;" target="_blank"><b>@CURSO_UNIVERSIDADE@</b></a>, expedido pela(o) <a href="@LINK_GRADUACAO@" style="text-decoration: underline;" target="_blank"><b>@UNIVERSIDADE@</b></a>, em <b>@DATA_EXPEDICAO_UNIVERSIDADE@</b>, cidade de <b>@CIDADE_UNIVERSIDADE@</b>, constando assim, <b>a aptidão documental para posse no cargo pleiteado.</b></p><p class="Texto_Justificado_Recuo_Primeira_Linha">Importa informar, que a análise da documentação acostada nos autos é realizada em conformidade com a legislação vigente para cursos de graduação, e consulta no e-Mec (portal eletrônico do Ministério da Educação - MEC), dedicado à regulação do ensino superior no Brasil, para consulta pública do cadastro da instituição e do curso.</p><p class="Texto_Justificado_Recuo_Primeira_Linha"><b>Todavia, importante clarificar que a Administração pode anular seus próprios atos, <u>quando eivados de vícios que os torna ilegais,</u> porque deles não se originam direitos; ou revogá-los, por motivo de conveniência ou oportunidade respeitados os direitos adquiridos, e ressalvada, em todos os casos, a apreciação judicial, consubstanciado nas Súmulas 473 e 346 do STF.</b></p><p class="Texto_Justificado_Recuo_Primeira_Linha">Desta feita, encaminhem-se os autos à <b>Secretaria de Estado da Administração via Gerência de Admissão de Pessoal - SEAD (21252),</b> à <b>Gerência de Modulação de Servidores,</b> à <b>Coordenação de Apoio Técnico</b> e à <b>Gerência de Folha de Pagamento e Registros Funcionais de SEDUC</b>, para conhecimento quanto a análise do Certificado e posterior deliberação.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Após, retornem-nos.</p><br/><p class="Texto_Justificado_Recuo_Primeira_Linha">Supervisão de Vida Funcional da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br/>'
    #assinatura = '<p style="text-align:center; font-family:Calibri; margin: 0 4px 0 4px;"><b>Isaura Cristina de Carvalho</b></p><p style="text-align:center; font-family:Calibri; margin: 0 4px 0 4px;">Supervisora de Vida Funcional</p><p style="text-align:center; font-family:Calibri; margin: 0 4px 0 4px;"></p><br/><p style="text-align:center; font-family:Calibri; margin: 0 4px 0 4px;"><b>Jaqueline Batista Lago</b></p><p style="text-align:center; font-family:Calibri; margin: 0 4px 0 4px;">Gerente de Direitos e Vantagens</p>'

    #2o despacho
    #assunto = '<p class="Texto_Alinhado_Esquerda"><b> Assunto: Inclusão de servidor</b></p>'
    #corpo_do_texto = '<br><br><p class="Texto_Justificado_Recuo_Primeira_Linha">Tratam os presentes autos acerca dos procedimentos de nomeação e posse, tendo em vista a aprovação do candidato <b>@Nome_Candidato@</b>, inscrito (a)  no CPF sob o n.º <b>@CPF@</b> no Concurso Público, para preenchimento de vagas no cargo de Professor III, regido pelo Edital nº 007/2022, de 15 de julho de 2022.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Em atendimento à solicitação expressa no presente caderno processual para  a inclusão do aludido(a) servidor(a) no Sistema de Recursos Humanos do Estado de Goiás - RHNet, a partir de <b>@DATA_EFETIVO_EXERCICIO@</b>, a Gerência de Folha de Pagamento e Registros Funcionais usa do presente expediente para informar que o pleito em questão foi atendido.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Assim sendo, encaminhe-se os autos à Gerência de Modulação de Servidores desta Pasta, para procedimentos sistêmicos de efetivação de modulação do(a) servidor(a) em questão no Sistema de Gestão Escolar/Modulação - SIGE/MDL, em unidade de lotação conforme o Termo de Efetivo Exercício acostado aos presentes autos, bem como a adoção dos demais atos afetos de competência regulamentar dessa Unidade Administrativa.</p><br><br><p class="Texto_Justificado_Recuo_Primeira_Linha_Esp_Simples">Goiânia, @DATA_ATUAL@.</p><br>'
    #assinatura = '<p class="Tabela_Texto_Centralizado">Tânia Cristina Araújo da Silva Souza</p><p class="Tabela_Texto_Centralizado">Gerente de Folha de Pagamento de Registros Funcionais</p>'
    #response = requisicao_incluir_despacho(token, 202500006017260, "Nome do Candidato Interessado", assunto, corpo_do_texto, assinatura)

    #termo de efetivo
    #corpo_do_texto = '<div style="margin-left:auto;margin-right:auto;width:90%;"><br><p class="Texto_Justificado_Recuo_Primeira_Linha" style="text-align: justify; text-indent: 35.4pt;">Atestamos para os devidos fins, que o(a) servidor(a) @Nome_Candidato@, CPF n.º @CPF@, nomeado para o cargo efetivo Professor III, entrará em exercício, com fulcro no art. 24, § 3º, da Lei n.º 20.756, de 28 de janeiro de 2020,&nbsp;<b>a partir de @DATA_EFETIVO_EXERCICIO@</b>, com lotação no(a) @LOTACAO@, jurisdicionada à Coordenação Regional de Educação de @CRE@, para desempenhar a função de PROFESSOR.</p><br><br><br><br><p class="Tabela_Texto_Centralizado"><b>@Nome_Candidato@</b></p><p class="Tabela_Texto_Centralizado">Servidor(a)</p><br><br><br><br><p class="Tabela_Texto_Centralizado"><b>HUDSON AMARAU DE OLIVEIRA</b></p><p class="Tabela_Texto_Centralizado">Superintendente de Gestão e Desenvolvimento de Pessoas</p><br></div>'
    
    #response = requisicao_incluir_termo_de_efetivo_exercicio_professor(token, 202500006017260, "Nome do Candidato Interessado", corpo_do_texto)
    try:
        response_data = response.json()
        print(response_data)
    except requests.exceptions.JSONDecodeError as e:
        print(f"Failed to decode JSON: {e}")