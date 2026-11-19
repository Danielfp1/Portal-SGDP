# Backup dos afastamentos em Excel

**Data:** 19/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/backup_afastamentos_lp_excel.py`

## O que faz

Copia `SGDP_SISTEMA_LP_AFASTAMENTOS` para um `.xlsx` ao lado do script. O arquivo não entra no git (`*.xlsx` está no `.gitignore`).

A cópia não fica em tabela no banco. Uma migration derruba tabela que não está nos modelos.

O arquivo tem duas abas:

| Aba | Conteúdo |
|-----|----------|
| `Afastamentos` | tabela inteira |
| `A apagar` | `sujeito_confirmacao = 1` que não é Licença-Prêmio nem `MANUAL_GEVAN` |

Licença-Prêmio e `MANUAL_GEVAN` permanecem. Licença-Prêmio vale `tipo_afastamento` `LP`, ou `tipo_de_ocorrencia` com "Licença-Prêmio" ou "Licença Prêmio". `MANUAL_GEVAN` é a sigla em `tipo_afastamento`. Linha com `sujeito_confirmacao` `0` ou vazio também permanece.

## Como rodar

Na raiz do Portal, só o arquivo:

```text
python app/scripts/licença_premio/backup_afastamentos_lp_excel.py
```

Para apagar depois que o Excel foi conferido (a aba `Afastamentos` precisa ter a mesma quantidade de linhas da tabela):

```text
python app/scripts/licença_premio/backup_afastamentos_lp_excel.py --apagar
```

Cada execução gera um arquivo novo, com data e hora no nome. A exclusão usa os ids dessa cópia e grava em lotes de 500.
