-- Lookup extra em SGDP_SISTEMA_LP_PROCESSOS_STATUS.
-- id 13 — Perda de objeto: status final. A linha permanece na Consulta.
-- Idempotente por id. IDENTITY_INSERT porque o id não sai do identity sozinho.
-- Não altera vínculo, quinquênio, ranking nem invalidado.

SET IDENTITY_INSERT dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS ON;

IF NOT EXISTS (
    SELECT 1
    FROM dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS
    WHERE id = 13
)
    INSERT INTO dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS (id, status, criado_em, atualizado_em)
    VALUES (13, N'Perda de objeto', GETDATE(), GETDATE());

SET IDENTITY_INSERT dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS OFF;

SELECT id, status
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS
WHERE id = 13;
