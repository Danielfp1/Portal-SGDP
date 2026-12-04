-- Copia evento_despacho_suplic para evento_despacho_concessorio
-- em SGDP_SISTEMA_LP_PROCESSOS.eventos_json.
--
-- Alvo: linha vigente, fora dos status 7 e 8, com bloco_despacho_concessorio
-- preenchido e número em evento_despacho_suplic. A chave do concessório
-- está vazia ou diferente desse número (na prorrogação ela guardava o anterior).
--
-- Não altera data_inicial_gozo, qtd_meses_concedido, status_id nem schema.
--
-- Rodar o arquivo inteiro. aplicar = 0 só lista. aplicar = 1 grava.
-- O agente não executa este script.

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

SELECT
    p.id,
    p.processo,
    p.status_id,
    LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_suplic'))) AS documento,
    NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))), N'') AS concessorio_atual
INTO #alvos
FROM SGDP_SISTEMA_LP_PROCESSOS AS p
WHERE p.invalidado = 0
  AND p.status_id NOT IN (7, 8)
  AND NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.bloco_despacho_concessorio'))), N'') IS NOT NULL
  AND NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_suplic'))), N'') IS NOT NULL
  AND ISNULL(NULLIF(LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_concessorio'))), N''), N'')
      <> LTRIM(RTRIM(JSON_VALUE(p.eventos_json, '$.evento_despacho_suplic')));

SELECT id, processo, status_id, documento, concessorio_atual
FROM #alvos
ORDER BY processo, id;

IF (SELECT aplicar FROM #params) = 1
BEGIN
    UPDATE p
    SET eventos_json = JSON_MODIFY(
        p.eventos_json,
        '$.evento_despacho_concessorio',
        a.documento
    )
    FROM SGDP_SISTEMA_LP_PROCESSOS AS p
    INNER JOIN #alvos AS a ON a.id = p.id;
END;
