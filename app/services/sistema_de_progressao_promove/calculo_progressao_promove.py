param = {
    "servidor": [],
    "Requisitos Obrigatórios": {
        "Dados do Servidor": {
            "Nível Atual": ...,
            "Data do Enquadramento": ...,
            "Data de Início dos Pontos": ...,
            "Pontuação Excedente da Última Evolução": ...,
        },
        "Afastamentos Não Considerados como Efetivo Exercício": {},
        "Desempenho no Exercício das Atribuições": {},
        "Aperfeiçoamentos": [
            {"Data de Validação": "dd-mm-aaaa", "Carga horária (Em horas)": "0", "Tipo da Atividade de Capacitação": "tipo"},
            ...,
            {"Data de Validação": "dd-mm-aaaa", "Carga horária (Em horas)": "0", "Tipo da Atividade de Capacitação": "tipo"}
        ]
    },
    "Requisitos Aceleradores": {},
    "Assunção de Responsabilidades": {
        "Pontuação Mensal": {},
        "Pontuação Única": {}
    }
}

def calcular_pontuacao(param: dict):
    ...