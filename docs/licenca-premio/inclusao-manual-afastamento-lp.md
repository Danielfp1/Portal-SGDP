# Inclusão manual de Licença-Prêmio

**Data:** 14/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Tela:** Cálculo → modal Detalhes → Licenças Prêmio Concedidas

## Situação

A **UI foi removida**. A reunião da SUPLIC (09/09/2026) recusou incluir e alterar licenças no sistema: o histórico completo virá do **SALIS** até 2020.

O endpoint `POST /incluir_afastamento_lp_manual` permanece na API e no BFF, sem botão na tela.

## Endpoint (sem uso na interface)

| Camada | Método | Rota |
|--------|--------|------|
| Portal (BFF) | `POST` | `/sistema_de_licenca_premio/incluir_afastamento_lp_manual` |
| API SGDP | `POST` | `/api/sistema_de_licenca_premio/incluir_afastamento_lp_manual` |

### Body

```json
{
  "vinculo_id": 12345,
  "data_de_inicio": "2024-01-10",
  "data_de_termino": "2024-02-08"
}
```

### Valores gravados

| Coluna | Valor |
|--------|-------|
| `vinculo_id` | do body |
| `cpf` | resolvido via `Vinculo` → `Servidor` |
| `data_de_inicio` / `data_de_termino` | do body |
| `tipo_de_ocorrencia` | `Licença-Prêmio` |
| `origem` | `inclusao_lp` (o script `app/scripts/licença_premio/tirar_sufixo_registro_manual_afastamentos.sql` não troca essa origem) |
| `sujeito_confirmacao` | `True` |
| `tipo_afastamento` | `LP` |

## Validações

1. Datas obrigatórias, parseáveis (`YYYY-MM-DD` na API) e `inicio <= fim`.
2. Prazo máximo: `(fim - inicio).days < 93` (menos de 3 meses; mesma regra do script Access).
3. Sem sobreposição no mesmo `vinculo_id` com:
   - qualquer registro em `SGDP_SISTEMA_LP_AFASTAMENTOS`;
   - registro em `SGDP_OCORRENCIAS` com `data_de_invalidacao IS NULL` e
     `tipo_de_ocorrencia` LIKE `%Licença-Prêmio%` ou `%Licença Prêmio%`.
4. Critério de interseção: `existente.inicio <= novo.fim AND existente.fim >= novo.inicio`.

Falhas de validação retornam HTTP `400` com `message` descritiva.
