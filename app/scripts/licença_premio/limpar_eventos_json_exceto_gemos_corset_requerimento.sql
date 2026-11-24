-- Limpa eventos de SGDP_SISTEMA_LP_PROCESSOS.eventos_json em todas as linhas.
-- Não altera schema.
--
-- Mantém o valor atual de:
--   evento_requerimento
--   evento_certidao_corset
--   evento_despacho_gemos
--   evento_anexo_gemos
--
-- Zera (a chave fica, com null):
--   evento_despacho_suplic
--   evento_ficha_analise
--   evento_despacho_concessorio
--   evento_despacho_indeferido
--
-- Apaga a chave:
--   evento_prints
--   evento_cre
--   evento_despacho_mdl
--   evento_anexo_mdl
--   bloco_despacho_concessorio
--
-- rhnet e conclusivo voltam ao objeto vazio (prints e despacho conclusivo saem).
-- Linha sem JSON ou com JSON inválido não entra. Linha invalidada entra.
--
-- Rodar o arquivo inteiro. aplicar = 0 só lista. aplicar = 1 grava.
-- TROQUE O NÚMERO NO INSERT DE #params, NA LINHA DO VALUES.

SET NOCOUNT ON;

IF OBJECT_ID('tempdb..#params') IS NOT NULL
    DROP TABLE #params;

CREATE TABLE #params (
    aplicar bit NOT NULL
);

-- TROQUE 0 POR 1 PARA GRAVAR. 0 só lista.
INSERT INTO #params (aplicar)
VALUES (0);

DECLARE @rhnet_vazio nvarchar(max) = N'{"lancado_em":null,"resposta_lancamento":null,"resultado":null,"usuario":null,"prints":[]}';
DECLARE @conclusivo_vazio nvarchar(max) = N'{"gerado_em":null,"resposta_lancamento":null,"resultado":null,"usuario":null,"link":null}';

IF OBJECT_ID('tempdb..#revisao') IS NOT NULL
    DROP TABLE #revisao;

SELECT
    p.id,
    p.processo,
    p.invalidado,
    CASE
        WHEN p.eventos_json IS NULL THEN N'sem json'
        WHEN ISJSON(p.eventos_json) <> 1 THEN N'json invalido'
        WHEN
            NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_suplic'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_ficha_analise'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_indeferido'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_prints'))), N'') IS NOT NULL
            OR (
                JSON_QUERY(p.eventos_json, '$.evento_prints') IS NOT NULL
                AND REPLACE(JSON_QUERY(p.eventos_json, '$.evento_prints'), N' ', N'') NOT IN (N'[]', N'null')
            )
            OR p.eventos_json LIKE N'%"evento_prints"%'
            OR p.eventos_json LIKE N'%"evento_cre"%'
            OR p.eventos_json LIKE N'%"evento_despacho_mdl"%'
            OR p.eventos_json LIKE N'%"evento_anexo_mdl"%'
            OR p.eventos_json LIKE N'%"bloco_despacho_concessorio"%'
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.rhnet.resultado'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.rhnet.lancado_em'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.rhnet.resposta_lancamento'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.rhnet.usuario'))), N'') IS NOT NULL
            OR (
                JSON_QUERY(p.eventos_json, '$.rhnet.prints') IS NOT NULL
                AND REPLACE(JSON_QUERY(p.eventos_json, '$.rhnet.prints'), N' ', N'') NOT IN (N'[]', N'null')
            )
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.resultado'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.gerado_em'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.lancado_em'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.resposta_lancamento'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.usuario'))), N'') IS NOT NULL
            OR NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.conclusivo.link'))), N'') IS NOT NULL
        THEN N'limpar'
        ELSE N'ja limpo'
    END AS situacao,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_requerimento'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_requerimento,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_certidao_corset'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_corset,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_gemos'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_despacho_gemos,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_anexo_gemos'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_anexo_gemos,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_suplic'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_suplic,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_ficha_analise'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_ficha,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_concessorio,
    CASE WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_indeferido'))), N'') IS NOT NULL THEN 1 ELSE 0 END AS tem_indeferido
INTO #revisao
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p;

SELECT
    situacao,
    invalidado,
    COUNT(*) AS qtd
FROM #revisao
GROUP BY situacao, invalidado
ORDER BY situacao, invalidado;

SELECT
    SUM(tem_requerimento) AS mantem_evento_requerimento,
    SUM(tem_corset) AS mantem_evento_certidao_corset,
    SUM(tem_despacho_gemos) AS mantem_evento_despacho_gemos,
    SUM(tem_anexo_gemos) AS mantem_evento_anexo_gemos,
    SUM(tem_suplic) AS zera_evento_despacho_suplic,
    SUM(tem_ficha) AS zera_evento_ficha_analise,
    SUM(tem_concessorio) AS zera_evento_despacho_concessorio,
    SUM(tem_indeferido) AS zera_evento_despacho_indeferido
FROM #revisao
WHERE situacao = N'limpar';

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    BEGIN TRAN;

UPDATE p
SET
    p.eventos_json = JSON_MODIFY(
        JSON_MODIFY(
            JSON_MODIFY(
                JSON_MODIFY(
                    JSON_MODIFY(
                        JSON_MODIFY(
                            JSON_MODIFY(
                                JSON_MODIFY(
                                    JSON_MODIFY(
                                        JSON_MODIFY(
                                            JSON_MODIFY(
                                                p.eventos_json,
                                                '$.evento_despacho_suplic',
                                                JSON_QUERY('null')
                                            ),
                                            '$.evento_ficha_analise',
                                            JSON_QUERY('null')
                                        ),
                                        '$.evento_despacho_concessorio',
                                        JSON_QUERY('null')
                                    ),
                                    '$.evento_despacho_indeferido',
                                    JSON_QUERY('null')
                                ),
                                '$.evento_prints',
                                NULL
                            ),
                            '$.evento_cre',
                            NULL
                        ),
                        '$.evento_despacho_mdl',
                        NULL
                    ),
                    '$.evento_anexo_mdl',
                    NULL
                ),
                '$.bloco_despacho_concessorio',
                NULL
            ),
            '$.rhnet',
            JSON_QUERY(@rhnet_vazio)
        ),
        '$.conclusivo',
        JSON_QUERY(@conclusivo_vazio)
    ),
    p.atualizado_em = GETDATE()
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
INNER JOIN #revisao AS r
    ON r.id = p.id
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND r.situacao = N'limpar';

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    COMMIT TRAN;

SELECT
    CASE WHEN aplicar = 1 THEN N'gravado' ELSE N'so conferencia' END AS resultado,
    (SELECT COUNT(*) FROM #revisao WHERE situacao = N'limpar') AS linhas_alvo
FROM #params;
