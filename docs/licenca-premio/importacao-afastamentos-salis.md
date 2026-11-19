# Importação de afastamentos SALIS

**Data:** 01/10/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/inserir_afastamentos_salis.py`

## O que faz

Lê um `.xlsx` e insere em `SGDP_SISTEMA_LP_AFASTAMENTOS`.

| Coluna | Valor |
|--------|-------|
| `sujeito_confirmacao` | `0` |
| `origem` | `SALIS` |
| `tipo_afastamento` | sigla fixa do SALIS, ou a sigla já usada na tabela para o mesmo `tipo_de_ocorrencia` |
| `vinculo_id` | cada vínculo do CPF que cruza o período da licença |
| `cpf` | o de `SGDP_SERVIDORES` |
| `data_de_inicio` / `data_de_termino` | da planilha, sem recortar ao intervalo do vínculo |
| `tipo_de_ocorrencia` | texto da planilha |

Linha com data de invalidação preenchida (ou coluna de invalidado marcada) não entra. Se a planilha não tiver essa coluna, nenhuma linha é descartada por invalidação. Se existir `ocorrencia_ja_existe`, só segue a linha marcada como não.

A coluna de vínculo da planilha não escolhe o registro. Cada linha entra pelo CPF e gera um afastamento para cada vínculo daquele CPF que cruza o período: `data_inicio` vazia ou até o fim da licença, e `data_fim` vazia ou no mínimo o início da licença. `situacao_vinculo` não filtra. As datas gravadas são as da planilha. CPF sem nenhum vínculo nesse intervalo não entra. Se o mesmo período e o mesmo tipo já existem em um vínculo, só esse vínculo é pulado.

## Tipo

Dois textos curtos do SALIS têm sigla fixa, independente do que já está na tabela: `TRATAMENTO DE SAÚDE` vira `LMA` e `DOENÇA EM PESSOA DA FAMÍLIA` vira `LMB`. O `tipo_de_ocorrencia` gravado continua o texto da planilha.

Nos demais textos, o script lê os pares que já existem em `SGDP_SISTEMA_LP_AFASTAMENTOS`. Quando o mesmo texto tem mais de uma sigla, usa a mais frequente entre as que não são `MANUAL_GEVAN`. `MANUAL_GEVAN` só é usada quando é a única sigla daquele texto. Texto que não está na tabela nem nesse de-para não é inserido; o resumo lista esses tipos.

## Como rodar

Na raiz do Portal, sem gravar:

```text
python app/scripts/licença_premio/inserir_afastamentos_salis.py "C:\caminho\salis.xlsx"
```

Também aceita `--arquivo "C:\caminho\salis.xlsx"`. Para gravar, acrescente `--inserir`. Aba diferente da primeira: `--aba "Nome"`.

Colunas reconhecidas (com ou sem acento): `cpf` (obrigatório), tipo de ocorrência (ou `ocorrência_a_mais`, ou `Tipo Licença (Descrição)`), data de início (ou `Data Início Prevista`, ou `Data Início Licença`), data de término (ou `Data Fim Prevista`, ou `Data Fim Licença`) e, se existir, data de invalidação (ou invalidado).

O resumo conta invalidados, tipos desconhecidos, CPF sem vínculo no período e o que já estava na tabela. As linhas que não entram (exceto as invalidadas) saem em `<planilha>_nao_inseridos.xlsx`, ao lado do arquivo. `Prontos para inclusão` conta afastamentos, um por vínculo, e pode passar do número de linhas da planilha.
