# Licença Prêmio — Análise SGDP

**Data:** 15/12/2026
**Repositórios:** `sgdp`, `Portal-SGDP`
**Tela:** `GET /sistema_de_licenca_premio/analise_sgdp_page`

A Análise SGDP abre em **Despacho Concessório** quando a URL não traz filtro. A lista não consulta o SEI.

## Página

Cada página traz **11** linhas. O padrão desta tela é `tamanho_per_page = 11` no BFF do Portal, na rota da API e no service. As outras listagens mantêm o próprio tamanho.

## Quem entra

Status 8 (Despacho Concessório) só entra quando `eventos_json.evento_despacho_concessorio` tem número. Nulo, chave ausente ou texto vazio ficam de fora. Vale na abertura, nos filtros e na busca pelo processo.

Os outros status aparecem sem esse evento.

A busca pelo processo e os filtros de atribuído, coordenação, status e cargo respeitam a mesma regra. Filtros marcados juntos continuam em OU, dentro dos processos válidos (`invalidado = 0`).

## Detalhes

O botão **Detalhes** usa `read_analise_sgdp_detalhes`, o mesmo da Consulta. Fora de produção (`AMBIENTE` diferente de `PROD`), a falha da consulta ao SEI não impede o modal: o link do processo fica vazio. Em produção, essa falha continua no erro 03.

## Retornar para a ficha

**Retornar p/ Análise** grava o status 5 (Ficha de análise). O campo do formulário manda `status_requerimento = 5`. Quem está no 5 segue saindo pelo Enviar ao SEI aceito, que leva ao 6.

`motivo_ajuste` é o texto desse retorno, na mesma linha: 500 caracteres, nulo. O botão grava só o status, então a coluna permanece nula. Um retorno que passe a gravar o texto substitui o anterior. A tela não mostra a coluna.

## Fora desta tela

Consultar o SEI para validar o despacho concessório. Tamanho de página das outras listagens. Parecer da Análise Final, concessório e indeferimento.

## Arquivos

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` (`analise_sgdp_page`) |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/sistema_de_licenca_premio.py` (`lista_requerimentos_analise_sgdp_service`) |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` (`lista_requerimentos_analise_sgdp_service`) |
