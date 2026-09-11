# Inclusão manual de Licença-Prêmio

**Data:** 13/07/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Tela:** Cálculo → modal Detalhes → Licenças Prêmio Concedidas

## Objetivo

Permitir que o analista inclua manualmente um período de Licença-Prêmio em `SGDP_SISTEMA_LP_AFASTAMENTOS` quando o registro ainda não existe no RH / Ocorrências.

## Fluxo na interface

1. Buscar servidor e selecionar vínculo em **Cálculo**.
2. Abrir **Detalhes**.
3. Na seção **Licenças Prêmio Concedidas**, clicar em **Adicionar novo registro de Licença Prêmio**.
4. Informar data início e data fim (`DD/MM/AAAA`).
5. Em sucesso, o modal de inclusão fecha e as três listagens são recarregadas.

## Endpoint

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
| `tipo_de_ocorrencia` | `Licença-Prêmio registro_manual` |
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
