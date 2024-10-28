# Sistema de Resposta aos Processos de Contratos Temporários

## Descrição

Sistema para responder aos processos de contratos temporários. Esse sistema verifica os vínculos do servidor, verificando as datas de início e término de cada vínculo, filtrando os contratos temporários, e baixa a ficha financeira do servidor para anexar ao processo do SEI uma declaração dos vínculos com a SEDUC e a ficha financeira do servidor.

## Requisitos

1. O sistema deve buscar os vínculos e a ficha financeira do servidor.
2. O sistema deve filtrar apenas os contratos temporários.
3. O sistema deve criar uma declaração dos vínculos com a SEDUC, anexar a ficha financeira do servidor e enviar por e-mail no processo SEI.