class Ocorrencia:
    def __init__(
            self,
            chave,
            vinculo,
            cpf,
            cod,
            rubrica,
            ano,
            mes,
            fracao, # Multiplicador
            valor_informado,
            status
    ):
        self.chave = chave
        self.vinculo = vinculo,
        self.cpf = cpf,
        self.cod = cod,
        self.rubrica = rubrica,
        self.ano = ano,
        self.mes = mes,
        self.fracao = fracao,
        self.valor_informado = valor_informado,
        self.status = status