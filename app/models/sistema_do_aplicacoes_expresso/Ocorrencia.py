class Ocorrencia:
    def __init__(
            self,
            chave,
            vinculo,
            cpf_servidor,
            cod_ocorrencia,
            rubrica,
            ano,
            mes,
            fracao, # Multiplicador
            valor_informado
    ):
        self.chave = chave
        self.vinculo = vinculo,
        self.cpf_servidor = cpf_servidor,
        self.cod_ocorrencia = cod_ocorrencia,
        self.rubrica = rubrica,
        self.ano = ano,
        self.mes = mes,
        self.fracao = fracao,
        self.valor_informado = valor_informado