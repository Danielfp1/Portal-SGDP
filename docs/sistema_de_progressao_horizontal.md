# Sistema de Progressão Horizontal

Todo mês, os professores efetivos que completaram 24 meses da úlitma progressão horizontal devem progredir. É preciso que seja feita uma planilha prévia para análise dos casos e após isso transformar essa planilha em um HTML, criar a portaria no SEI e criar a portaria formatada da SEAD.

## Etapas

### Criar planilha inicial
Cria as duas planilhas iniciais - "ProgHorizontal" e "RelatorioEstendidoPH" - as duas têm as mesmas pessoas, porém o relatório estendido traz dados que são interessantes para as próximas etapas da analise.

### Análise do tempo de afastamento
De acordo com a Lei n.º 13.909, de 25 de setembro de 2001, a progressão não pode ocorre em alguns casos. Resumindo, são dois - Não está na folha ou tem mais de 120 dias de licença para tratamento de saúde no período de interstício da última evolução. ATENÇÃO: Caso a pessoa tenha progredido a última vez, ao invés de 24 meses, 24 meses e 20 dias, esse tempo a mais é descontado do total de dias de licenças.
Rodando o script de busca_manual, será feito usando multiprocessamento a busca de todos os afastamentos. Após isso, rodando tempo_afastamento cria a planilha "ContagemTempoAfastamento", que mostra o tempo certo de cada um. Com isso podemos filtrar e apagar das planilhas "ProgHorizontal" e "RelatorioEstendidoPH" os que não devem progredir.

### Cálculo do impacto
O cálculo do impacto é feito para sabermos quanto as progressões do mês vão gerar de gastos a mais na folha, ele calcula a diferença do vencimento efetivo de cada servidore e a diferença de todas as rubricas que dependem do vencimento efetivo. Somando esses valores, adiciona mais 42,00% para efetivo com data início antes de 06/07/2017 e para os mais novos 27,735%.
O impacto é feito agora pois na planilha do "ImpactoEstendido" conseguimos ver quem está fora da folha de pagamento. Quem não tem vencimento efetivo, podemos tirar. É sempre importante deixar o Hudson a par desses casos.