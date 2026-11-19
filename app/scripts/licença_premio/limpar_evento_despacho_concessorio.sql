-- Zera evento_despacho_concessorio em SGDP_SISTEMA_LP_PROCESSOS.eventos_json.
-- A chave permanece no JSON, com null. Não altera schema.
--
-- Só grava linha vigente cujo valor atual é o documento da mesma linha.
-- Processo ausente, invalidado, chave já vazia ou documento diferente só aparece
-- na conferência.
--
-- Rodar o arquivo inteiro. aplicar = 0 só lista. aplicar = 1 grava.
-- O valor fica no INSERT de #params.

SET NOCOUNT ON;

IF OBJECT_ID('tempdb..#params') IS NOT NULL
    DROP TABLE #params;

CREATE TABLE #params (
    aplicar bit NOT NULL
);

INSERT INTO #params (aplicar)
VALUES (0);

IF OBJECT_ID('tempdb..#alvos') IS NOT NULL
    DROP TABLE #alvos;

CREATE TABLE #alvos (
    processo nvarchar(20) NOT NULL,
    documento nvarchar(20) NOT NULL
);

INSERT INTO #alvos (processo, documento) VALUES
    (N'202600006106619', N'98617980'),
    (N'202600006110739', N'98618020'),
    (N'202600006105398', N'98618022'),
    (N'202600006112619', N'98618044'),
    (N'202600006105693', N'98618062'),
    (N'202600006109156', N'98618053'),
    (N'202600006106216', N'98618088'),
    (N'202600006111107', N'98618105'),
    (N'202600006104617', N'98618112'),
    (N'202600006104841', N'98618116'),
    (N'202600006110954', N'98619274'),
    (N'202600006086818', N'98619281'),
    (N'202600006110025', N'98619282'),
    (N'202600006105085', N'98619297'),
    (N'202600006104334', N'98619284'),
    (N'202600006086198', N'98619301'),
    (N'202600006104561', N'98619306'),
    (N'202600006111054', N'98619311'),
    (N'202600006102129', N'98619313'),
    (N'202600006102183', N'98619325'),
    (N'202600006107271', N'98619329'),
    (N'202600006109741', N'98619331'),
    (N'202600006107395', N'98619347'),
    (N'202600006112873', N'98619355'),
    (N'202600006080429', N'98619359'),
    (N'202600006113261', N'98619444'),
    (N'202600006107028', N'98619450'),
    (N'202600006104272', N'98619469'),
    (N'202600006102330', N'98619496');

IF OBJECT_ID('tempdb..#revisao') IS NOT NULL
    DROP TABLE #revisao;

SELECT
    a.processo,
    a.documento AS documento_esperado,
    p.id AS processo_lp_id,
    p.invalidado,
    LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))) AS documento_atual,
    CASE
        WHEN p.id IS NULL THEN N'processo nao encontrado'
        WHEN p.invalidado = 1 THEN N'invalidado'
        WHEN p.eventos_json IS NULL THEN N'sem json'
        WHEN NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))), N'') IS NULL THEN N'chave ja vazia'
        WHEN LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))) <> a.documento THEN N'documento diferente'
        ELSE N'limpar'
    END AS situacao
INTO #revisao
FROM #alvos AS a
LEFT JOIN dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
    ON LTRIM(RTRIM(p.processo)) = a.processo;

SELECT
    processo,
    processo_lp_id,
    documento_esperado,
    documento_atual,
    situacao
FROM #revisao
ORDER BY situacao, processo, processo_lp_id;

SELECT
    situacao,
    COUNT(*) AS qtd
FROM #revisao
GROUP BY situacao
ORDER BY situacao;

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    BEGIN TRAN;

UPDATE p
SET
    p.eventos_json = JSON_MODIFY(
        p.eventos_json,
        '$.evento_despacho_concessorio',
        JSON_QUERY('null')
    ),
    p.atualizado_em = GETDATE()
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
INNER JOIN #revisao AS r
    ON r.processo_lp_id = p.id
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND r.situacao = N'limpar';

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    COMMIT TRAN;

SELECT
    CASE WHEN aplicar = 1 THEN N'gravado' ELSE N'so conferencia' END AS resultado,
    (SELECT COUNT(*) FROM #revisao WHERE situacao = N'limpar') AS linhas_alvo
FROM #params;
