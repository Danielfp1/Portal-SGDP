# Licença Prêmio — Fluxograma do processo

**Data do diagrama:** 11/07/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Público:** servidores da **GEVAN** (Gerência de Vantagens)

## Edição online

Abrir e editar no Excalidraw:

[https://excalidraw.com/#json=yIghK0eSVqWKIeDONMmRV,C-khSkVLKc9wiDiXCBrI_Q](https://excalidraw.com/#json=yIghK0eSVqWKIeDONMmRV,C-khSkVLKc9wiDiXCBrI_Q)

## Arquivos versionados

| Arquivo | Uso |
|---------|-----|
| [licenca-premio-fluxograma.excalidraw](assets/licenca-premio-fluxograma.excalidraw) | Fonte editável (Excalidraw) |
| [licenca-premio-fluxograma.png](assets/licenca-premio-fluxograma.png) | Preview / exportação raster (pode estar desatualizado até reexportar do `.excalidraw`) |
| [licenca-premio-fluxograma.svg](assets/licenca-premio-fluxograma.svg) | Exportação vetorial (idem) |

## Preview

![Fluxograma do processo de Licença-Prêmio](assets/licenca-premio-fluxograma.png)

## Resumo do fluxo

Cobre o ciclo de análise do processo LP, alinhado aos status em `SGDP_SISTEMA_LP_PROCESSOS_STATUS`:

1. **Análise SUPLIC** — calcula o vínculo (quinquênios e LPs), elabora o despacho e encaminha o processo. O encaminhamento só segue com a ficha já no SEI; o envio vai para CORSET e GEMOS e o status passa a 2  
2. **Análise CORSET** — verifica PAD e gera certidão. NADA CONSTA grava Análise Final (6). CONSTA grava Consta PAD (3). Nos outros status, a certidão só atualiza o número  
3. **Consta PAD** / **Indeferido** — se houver PAD (ou análise final desfavorável), despacho de indeferimento e fim  
4. **Análise GEMOS** — quem já está neste status permanece. A certidão não envia mais para cá  
5. **Correção** — preenche a ficha, emite o PDF e, no Enviar ao SEI aceito, volta ao status de onde veio pelo Voltar para correção. Sem esse retorno, inclusive reabertura, vai para Análise Final (6). Despacho concessório ainda no bloco sai dele nesse envio; as chaves saem do JSON e o documento continua no processo  
6. **Análise Final** — tela Análise Final: parecer favorável segue para Despacho Concessório (8); desfavorável vai para Indeferido (7). Sem documento no SEI. Ver [analise-final.md](analise-final.md)  
7. **Despacho Concessório** — despacho com anexo da Ficha  
8. **RH NET** — lançamento e captura de tela  
9. **Despacho Conclusivo** — anexa ocorrência e gera despacho conclusivo  
10. **Finalizado**

Status **0 — Não é LP** e **12 — Finalizado Indeferido** existem no lookup e não são etapas deste fluxo. Encaminhar um indeferido continua gravando o status 11.

## Documentos criados no SEI por unidade

Correspondem ao bloco “Documentos criados no SEI por cada unidade” do Excalidraw.

### SUPLIC

- **DESPACHO** — Encaminhamento concomitante GEMOS e CORSET
- **FICHA DE ANÁLISE**
- **DESPACHO** — Quinquênios/Licenças concedidos

### GEMOS

- **DESPACHO** — Resposta à Regional
- **MODULAÇÃO do Servidor**

Ver [siglas-e-unidades-sei.md](../../../sgdp/docs/siglas-e-unidades-sei.md) (sigla legada: GEMORF).

### CORSET

- **CERTIDÃO** — Verificação de PAD

### SGDP

- **OCORRÊNCIA** no RH NET
- **DESPACHO** — Encaminhamento concomitante CRE e SUCA (`CriarDespachoFinal`; HTML versionado: [despacho-sgdp.md](despacho-sgdp.md))

## Documentação relacionada

- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Despacho SUPLIC (SEI)](despacho-suplic.md)
- [Despacho conclusivo SGDP (SEI)](despacho-sgdp.md)
- [Certidão CORSET e relatório de modulação](certidao-corset-e-relatorio-de-modulacao.md)
- [Análise SGDP](analise-sgdp.md)
