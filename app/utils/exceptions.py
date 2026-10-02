class ErroBuscarProcessoSei(Exception):
    """Usado para erros ao buscar processos no SEI"""
    def __init__(self, mensagem="Erro ao buscar o processo no SEI."):
        super().__init__(mensagem)

class ErroRealizarLoginSei(Exception):
    """Usado para erros ao tentar logar no SEI"""
    def __init__(self, mensagem="Erro ao realizar login no sistema SEI."):
        super().__init__(mensagem)

class ErroTrocarUnidadeSei(Exception):
    """Usado para erros ao buscar processos no SEI"""
    def __init__(self, mensagem="Erro ao trocar de unidade no SEI."):
        super().__init__(mensagem)

class ErroReabrirProcessoSei(Exception):
    """Usado para erros ao buscar processos no SEI"""
    def __init__(self, mensagem="Erro ao reabrir o processo."):
        super().__init__(mensagem)

class ErroIncluirDocumentoSei(Exception):
    """Usado para erros ao buscar processos no SEI"""
    def __init__(self, mensagem="Erro ao incluir documento no processo."):
        super().__init__(mensagem)

class ErroLinkDocumentoSei(Exception):
    """Usado para erros ao buscar processos no SEI"""
    def __init__(self, mensagem="Erro ao buscar link de documento na arvore."):
        super().__init__(mensagem)        

class ErroEnviarProcessoSei(Exception):
    """Usado para erros ao encaminhar processos no SEI"""
    def __init__(self, mensagem="Erro ao enviar processo."):
        super().__init__(mensagem)

class ErroEncaminharEmail(Exception):
    """Usado para erros ao encaminhar email"""
    def __init__(self, mensagem="Erro ao encaminhar email."):
        super().__init__(mensagem)

class ErroLogarZoom(Exception):
    """Usado para erros ao encaminhar email"""
    def __init__(self, mensagem="Erro ao logar no zoom."):
        super().__init__(mensagem)

class ErroCriarReuniao(Exception):
    """Usado para erros ao encaminhar email"""
    def __init__(self, mensagem="Erro ao criar a sala de reunião."):
        super().__init__(mensagem)
        
class ErroTirarPrintContracheque(Exception):
    """Usado para erros durante a captura de prints"""
    def __init__(self, mensagem="Erro ao capturar print do contracheque."):
        super().__init__(mensagem)

class ErroAnexarDocumento(Exception):
    """Usado para erros durante a captura de prints"""
    def __init__(self, mensagem="Erro ao anexar o documento no processo."):
        super().__init__(mensagem)

class ErroAoGerarDareLiquido(Exception):
    """Usado para erros durante a geração do dare no siofi"""
    def __init__(self, mensagem="Erro ao gerar dare liquido."):
        super().__init__(mensagem)

class ErroGarantirReceitaAberta(Exception):
    """Usado para erros durante a geração de dare no site economia"""
    def __init__(self, mensagem="Erro ao anexar o documento no processo."):
        super().__init__(mensagem)
    
class ErroRenomearPDF(Exception):
    """Usado para erro no PDF's sistema GEROF"""
    def __init__(self, mensagem="Erro ao renomear PDF"):
        super().__init__(mensagem)

class ErroPreencherContribuinte(Exception):
    """Usado para erro ao tentar preencher a receita Contribuinte"""
    def __init__(self, mensagem="Erro ao Preencher informações do Contribuinte"):
        super().__init__(mensagem)

class ErroGerarDaresEconomia(Exception):
    """Usado para erro ao tentar gerar os dares no site da economia"""
    def __init__(self, mensagem="Erro ao gerar dare economia"):
        super().__init__(mensagem) 


class ErroLiquidarEmpenho(Exception):
    """Usado para erro ao tentar liquidar algum empenho no SIOF"""
    def __init__(self, mensagem="Erro ao liquidar empenho"):
        super().__init__(mensagem)

class ErroEnviarRascop(Exception):
    """Usado para erro quando tentar gerar e enviar o Rascunho de OP para o SEI"""
    def __init__(self, mensagem="Erro ao enviar rascunho de op"):
        super().__init__(mensagem)

class ErroFolhaBloqueada(Exception):
    """Usado quando a folha do RHNet está bloqueada e não aceita lançamentos"""
    def __init__(self, mensagem="Folha bloqueada. Aguarde liberação do sistema."):
        super().__init__(mensagem)

class ErroPeriodoAquisitivoNaoAberto(Exception):
    """Usado quando o período aquisitivo ainda não abriu no RHNet, porque o anterior não completou os 30 dias"""
    def __init__(self, mensagem="O período aquisitivo ainda não abriu no RHNet."):
        super().__init__(mensagem)