UPDATE SGDP_SISTEMA_LP_PROCESSOS_STATUS
SET status = N'Análise Final'
WHERE id = 6
  AND status = N'Análise Secretária';
