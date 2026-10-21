-- Remove chaves legadas evento_despacho_mdl e evento_anexo_mdl de
-- SGDP_SISTEMA_LP_PROCESSOS.eventos_json. Não altera schema.
-- As chaves ativas da etapa GEMOS (evento_despacho_gemos, evento_anexo_gemos)
-- permanecem. Rodar manualmente; o agente não executa.

UPDATE SGDP_SISTEMA_LP_PROCESSOS
SET eventos_json = JSON_MODIFY(
    JSON_MODIFY(eventos_json, '$.evento_despacho_mdl', NULL),
    '$.evento_anexo_mdl',
    NULL
)
WHERE eventos_json IS NOT NULL
  AND (
    eventos_json LIKE N'%"evento_despacho_mdl"%'
    OR eventos_json LIKE N'%"evento_anexo_mdl"%'
  );
