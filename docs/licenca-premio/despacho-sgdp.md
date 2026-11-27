# Licença Prêmio — Despacho conclusivo SGDP

**Status:** template versionado; **não** ligado a tela nem ao Elaborar despacho.  
**Data:** 18/09/2026  
**Repositórios:** `Portal-SGDP`

Documento: **DESPACHO — Encaminhamento concomitante CRE e SUCA** (unidade SGDP, status 10 Despacho Conclusivo). Extraído da função Access `CriarDespachoFinal` (`despachoNome` = Conclusivo). Não confundir com os despachos da SUPLIC (unidade `12479`) em [despacho-suplic.md](despacho-suplic.md).

## Fluxo no Access (não implementado no Portal)

Depois do lançamento no RHNet e da inclusão dos prints:

1. Consulta o despacho concessório (`eventoDespachoConcessorio` em `REQUISICOES_DESPACHOS`; se vazio, `BuscarEvento`) na unidade SUPLIC `12479` para obter o `LinkAcesso`.
2. Inclui o despacho conclusivo na unidade SGDP `15916`.
3. Inclui o documento no bloco de assinatura `1677532`.
4. Envia o processo à SUCA (`6627`) e, em seguida, à CRE (unidade SEI da coordenação regional ou da lotação se `CENTRALIZADA`).
5. Atualiza status Access para `Enviado SUCA e CRE`.

O Portal **não** executa esses passos. Recriar prints RHNet, bloco de assinatura e envio SEI ficam fora desta extração.

## Contexto técnico

| Item | Valor |
|------|--------|
| Template (runtime) | `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\despacho_sgdp_conclusivo.html` |
| Template (git) | [`templates/despacho_sgdp_conclusivo.html`](templates/despacho_sgdp_conclusivo.html) — cópia versionada; sincronizar com Z: ao alterar o HTML |
| Função Access | `CriarDespachoFinal` |
| `IdUnidade` (inclusão) | `15916` (SEDUC/SGDP-15916) |
| Consulta do concessório | unidade SUPLIC `12479` (`IdSuplic`) |
| Tipo no Access | `Conclusivo` |
| Destinos após inclusão | SUCA `6627`, depois CRE (`unidadeSEI` / `UnidSup`) |
| Bloco de assinatura Access | `1677532` |

O `@cargo@` usa o mesmo texto do card da ficha (descrição crua do cargo mais a letra de `nivel_salarial`). A linha `Função:` fica abaixo de `Cargo:` e sai do HTML quando a modulação não tem função. Endereçamento inclui `@vinculo@`. Assunto fixo `Licença-prêmio`. Nome do Superintendente vai literal no HTML, como no Access.

`@prints@` entra como HTML (âncoras `DocumentoFormatado` + `LinkAcesso` dos prints RHNet, ligadas por vírgula e « e »). `@periodos_gozo@` entra como texto em linha (`de {dataIni} a {dataFim}`, com vírgula / « e »), não como lista de parágrafos. `gerar_datas_de_gozo` usa a mesma ordem de fatias do concessório: a primeira fecha o quinquênio já aberto, quando houver; o restante segue em blocos de 3 e o que não fecha 3 fica no fim.

Placeholders:

| Placeholder | Origem no Access |
|-------------|------------------|
| `@cpf@` | parâmetro `CPF` |
| `@cargo@` | Mesmo texto do card da ficha. `Agente Administrativo Educacional Técnico - 22.493` com `J` → `Agente Administrativo Educacional Técnico, Nível "J"`. `Professor - IV` com letra `G` → `Professor, Classe IV, Nível "G"`. Sem letra, não entra `Nível` nem `Referência` no fim |
| `@funcao@` | Função da modulação vigente, sem código. Sem função, a linha não entra no HTML |
| `@vinculo@` | parâmetro `vinculo` |
| `@lotacao@` | parâmetro `LOTACAO` |
| `@assunto@` | fixo `Licença-prêmio` |
| `@link_acesso_concessorio@` | `LinkAcesso` da consulta ao despacho concessório (`eventoDespachoConcessorio`, unidade `12479`) |
| `@evento_concessorio@` | `eventoDespachoConcessorio` (texto da âncora) |
| `@qtd_meses@` | `insertMeses` |
| `@nome_servidor@` | `insertNome` |
| `@periodos_gozo@` | `gerar_datas_de_gozo` — períodos de gozo a partir de `data_inicial_gozo` e `qtd_meses_concedido`, com os quinquênios do processo. A primeira fatia fecha o quinquênio aberto (`3 − meses_usufruidos` de 1 ou 2 meses); sem esse quinquênio, blocos de 3 e o resto no fim |
| `@prints@` | âncoras HTML dos prints incluídos no SEI (`RequisicaoIncluirPrints`, um por quinquênio) |

O teor do Access traz «estatuário» (grafia da função). Não incluir `DESPACHO Nº…` no HTML — o SEI gera o número.

## Fora de escopo

- Ligar o HTML a tela, status 10 ou ao botão Elaborar despacho
- Recriar prints RHNet, bloco de assinatura ou `enviar_processo` SUCA/CRE
- Montar no Portal as listas `@prints@` e `@periodos_gozo@` (hoje só no Access)

## Relacionado

- [Despacho SUPLIC (SEI)](despacho-suplic.md)
- [Fluxograma do processo](fluxograma-processo.md)
- [Ações por status e perfil](acoes-por-status-e-perfil.md)
