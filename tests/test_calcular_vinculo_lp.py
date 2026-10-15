"""Regressão: Recalcular na ficha não pode quebrar ao usar o número do processo."""

import unittest
from unittest.mock import MagicMock, patch

from app.services.sistema_de_licenca_premio import calculo_vinculo_lp as mod

_URL_CONFIRMACAO = "/api/sistema_de_licenca_premio/salvar_ocorrencias_confirmadas"
_ALVO_DADOS_SERVIDOR = (
    "app.services.sistema_de_licenca_premio.sistema_de_licenca_premio"
    ".buscar_dados_do_servidor_service"
)


def _dados_servidor() -> dict:
    return {
        "status": "success",
        "data": {
            "cpf": "000.000.000-00",
            "data_nascimento": "1980-01-01",
            "cargo_atual": "Admin",
            "data_inicio_vinculo": "2000-01-01",
        },
    }


class CalcularVinculoProcessoTest(unittest.TestCase):
    def _chamar(self, processo=None):
        post = MagicMock(return_value={"status": "success", "data": []})
        kwargs = {
            "afastamentos_confirmados": [],
            "lp_confirmadas": [],
            "averbacoes_ids": [7],
        }
        if processo is not None:
            kwargs["processo"] = processo
        with patch(_ALVO_DADOS_SERVIDOR, return_value=_dados_servidor()), \
             patch.object(mod, "montar_payload_calculo_vinculo", return_value={"quinquenios": [{}]}), \
             patch.object(mod, "_post_json", post):
            resultado = mod.calcular_vinculo_lp_service(24999, 1, **kwargs)
        return resultado, post

    def test_sem_processo_conclui_sem_excecao(self):
        resultado, post = self._chamar()
        self.assertEqual(resultado["status"], "success")
        urls = [call.args[0] for call in post.call_args_list]
        self.assertNotIn(_URL_CONFIRMACAO, urls)

    def test_com_processo_grava_ocorrencias_confirmadas(self):
        resultado, post = self._chamar("202500006057372")
        self.assertEqual(resultado["status"], "success")
        gravacoes = [
            call for call in post.call_args_list
            if call.args[0] == _URL_CONFIRMACAO
        ]
        self.assertEqual(len(gravacoes), 1)
        corpo = gravacoes[0].args[1]
        self.assertEqual(corpo["processo"], "202500006057372")
        self.assertEqual(corpo["vinculo_id"], 24999)
        self.assertEqual(corpo["averbacoes"], [7])


def _averbacao(ocorrencia_id: int, inicio: str) -> dict:
    return {
        "id": ocorrencia_id,
        "data_de_inicio": inicio,
        "data_de_termino": "2010-01-01",
    }


class SelecionarAverbacoesTest(unittest.TestCase):
    def setUp(self):
        self.lista = [
            _averbacao(2, "2010-01-01"),
            _averbacao(1, "2005-06-01"),
            _averbacao(3, "2015-03-01"),
        ]

    def test_ausente_fica_com_a_mais_antiga(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, None)
        self.assertEqual([item["id"] for item in escolhidas], [1])

    def test_lista_vazia_nao_marca_nenhuma(self):
        self.assertEqual(mod.selecionar_averbacoes(self.lista, []), [])

    def test_intersecao_mantem_a_ordem_da_lista(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, [3, 2, 99])
        self.assertEqual([item["id"] for item in escolhidas], [2, 3])

    def test_intersecao_vazia_volta_a_mais_antiga(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, [99])
        self.assertEqual([item["id"] for item in escolhidas], [1])


if __name__ == "__main__":
    unittest.main()
