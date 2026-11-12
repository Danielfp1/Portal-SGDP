-- Liga a sigla SEI tereza.lima a TEREZA CRISTINA GUIMARAES CORREA LIMA.
-- A coluna estava com o CPF (30244684120), e o filtro da Licença Prêmio
-- mostrava o login e o nome como duas pessoas.
-- usuario_sei_id 100029627 permanece.

UPDATE SGDP_USUARIOS_SEI
SET sigla = 'tereza.lima',
    atualizado_em = SYSDATETIME()
WHERE id = 53
  AND servidor_id = 25741
  AND usuario_sei_id = 100029627
  AND sigla = '30244684120';
