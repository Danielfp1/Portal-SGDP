-- Tira espaço, tabulação e quebra de linha das pontas de SGDP_SISTEMA_LP_PROCESSOS.processo.
-- Se já existe vigente com o número limpo, copia para ela vínculo, analista e
-- evento de documento que ela ainda não tem, e invalida a linha suja.
-- Texto com espaço no meio (HISTORICO DE LICENÇAS) não entra.

SELECT
    id,
    invalidado,
    analista_id,
    vinculo_id,
    eventos_json,
    LTRIM(RTRIM(REPLACE(REPLACE(REPLACE(processo, CHAR(9), N''), CHAR(10), N''), CHAR(13), N''))) AS limpo,
    CASE
        WHEN processo = LTRIM(RTRIM(REPLACE(REPLACE(REPLACE(processo, CHAR(9), N''), CHAR(10), N''), CHAR(13), N'')))
        THEN 1
        ELSE 0
    END AS exato
INTO #lp_numero
FROM SGDP_SISTEMA_LP_PROCESSOS;

UPDATE destino
SET
    vinculo_id = COALESCE(destino.vinculo_id, origem.vinculo_id),
    analista_id = COALESCE(destino.analista_id, origem.analista_id)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa
    ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo
   AND suja.id <> limpa.id
   AND suja.invalidado = 0
   AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem
    ON origem.id = suja.id
WHERE limpa.invalidado = 0
  AND limpa.exato = 1
  AND limpa.limpo <> N'';

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_requerimento',
    JSON_VALUE(origem.eventos_json, '$.evento_requerimento')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_requerimento') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_requerimento') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_despacho_suplic',
    JSON_VALUE(origem.eventos_json, '$.evento_despacho_suplic')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_despacho_suplic') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_despacho_suplic') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_certidao_corset',
    JSON_VALUE(origem.eventos_json, '$.evento_certidao_corset')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_certidao_corset') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_certidao_corset') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_despacho_gemos',
    JSON_VALUE(origem.eventos_json, '$.evento_despacho_gemos')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_despacho_gemos') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_despacho_gemos') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_anexo_gemos',
    JSON_VALUE(origem.eventos_json, '$.evento_anexo_gemos')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_anexo_gemos') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_anexo_gemos') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_ficha_analise',
    JSON_VALUE(origem.eventos_json, '$.evento_ficha_analise')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_ficha_analise') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_ficha_analise') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_despacho_concessorio',
    JSON_VALUE(origem.eventos_json, '$.evento_despacho_concessorio')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_despacho_concessorio') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_despacho_concessorio') IS NOT NULL;

UPDATE destino
SET eventos_json = JSON_MODIFY(
    COALESCE(destino.eventos_json, N'{}'),
    '$.evento_despacho_indeferido',
    JSON_VALUE(origem.eventos_json, '$.evento_despacho_indeferido')
)
FROM SGDP_SISTEMA_LP_PROCESSOS AS destino
INNER JOIN #lp_numero AS limpa ON limpa.id = destino.id
INNER JOIN #lp_numero AS suja
    ON suja.limpo = limpa.limpo AND suja.id <> limpa.id
   AND suja.invalidado = 0 AND suja.exato = 0
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS origem ON origem.id = suja.id
WHERE limpa.invalidado = 0 AND limpa.exato = 1 AND limpa.limpo <> N''
  AND JSON_VALUE(destino.eventos_json, '$.evento_despacho_indeferido') IS NULL
  AND JSON_VALUE(origem.eventos_json, '$.evento_despacho_indeferido') IS NOT NULL;

UPDATE suja_real
SET
    invalidado = 1,
    data_invalidacao = SYSDATETIME(),
    motivo_invalidacao = N'Número repetido com espaço ou tabulação'
FROM SGDP_SISTEMA_LP_PROCESSOS AS suja_real
INNER JOIN #lp_numero AS suja ON suja.id = suja_real.id
WHERE suja.invalidado = 0
  AND suja.exato = 0
  AND suja.limpo <> N''
  AND EXISTS (
      SELECT 1
      FROM #lp_numero AS limpa
      WHERE limpa.limpo = suja.limpo
        AND limpa.invalidado = 0
        AND limpa.exato = 1
  );

UPDATE processo_lp
SET processo = numeros.limpo
FROM SGDP_SISTEMA_LP_PROCESSOS AS processo_lp
INNER JOIN #lp_numero AS numeros ON numeros.id = processo_lp.id
WHERE numeros.exato = 0
  AND numeros.limpo <> N''
  AND (
      processo_lp.invalidado = 1
      OR NOT EXISTS (
          SELECT 1
          FROM SGDP_SISTEMA_LP_PROCESSOS AS outra
          INNER JOIN #lp_numero AS outra_numero ON outra_numero.id = outra.id
          WHERE outra_numero.limpo = numeros.limpo
            AND outra.id <> processo_lp.id
            AND outra.invalidado = 0
      )
  );

DROP TABLE #lp_numero;
