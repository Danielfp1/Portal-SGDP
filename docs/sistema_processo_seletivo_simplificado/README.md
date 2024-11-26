# Sistema do Processo Seletivo Simplificado

## Descrição

Sistema para auxiliar na organização e controle da seleção de candidatos para contratação temporária.

![fluxo](pss.png)

## Requisitos

1. (Execução única) O sistema deve gerar uma declaração com todas as funções exercidas pelo candidato que trabalhou na SEDUC nos últimos 5 anos.
2. O sistema deve classificar a posição de cada candidato de acordo com o edital.
3. O sistema deve permitir solicitar os `n` primeiros candidatos de acordo com a classificação por município e disciplina e agrupá-los em "listas". Durante a solicitação, o sistema deve guardar o motivo da convocação de cada candidato e alertar quando não houver candidatos suficientes para preencher a solicitação naquele munícipio e disciplina, permitindo que candidatos de outros municípios sejam oferecidos a vaga.
4. O sistema deve gerar um documento de convocação e publicar no site da SEDUC e enviar por e-mail para o candidato e coordenação regional.
5. O sistema deve permitir a manipulação da fila de acordo com as regras do edital (ex: remover por desistência, mover para o final da fila, mudar de região, etc).
6. O sistema deve permitir a consulta de candidatos por nome, CPF, município, disciplina, etc. e gerar relatórios de candidatos por município, disciplina, etc.
7. O sistema deve alertar quando a vigência do edital estiver próxima do fim (avisar 18 meses após a publicação do edital).
8. (Sistema de inclusão) O sistema deve alertar quando a vigência do contrato do candidato estiver próxima do fim (avisar 1 mês antes do fim do contrato).
9. (Sistema de inclusão) O sistema deve alertar quando o candidato for incluído para outro município e cargo.
10. O sistema deve remover definitivamente a inscrição da fila nos casos de desistência (formal ou informal) e indisponibilidade para assumir a vaga (ex: indisponibilidade de carga horária ou turno) e temporariamente nos casos de licença médica, licença maternidade e paternidade.
11. (Sistema de rescisão) O sistema deve emitir um relatório para as regionais 1 mês antes das marcas de 3 e 5 anos de contrato para possibilidade de prorrogação ou renovação do contrato.
12. (Sistema de rescisão) O sistema deve sinalizar se o candidato deve retornar ou não para a fila após o término do contrato.