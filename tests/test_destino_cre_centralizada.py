"""Centralizada cita a unidade de lotação. CRE de cidade permanece."""

import unittest

from app.services.sistema_de_licenca_premio.despacho_suplic import (
    _destino_cre_encaminhamento,
    _formatar_nome_cre,
    _trecho_intermedio_concessorio,
)


class DestinoCreCentralizadaTest(unittest.TestCase):
    def test_encaminhamento_com_nome(self):
        texto = _destino_cre_encaminhamento(
            "CENTRALIZADA", "SUPERINTENDÊNCIA DE GESTÃO",
        )
        self.assertEqual(texto, "unidade de lotação SUPERINTENDÊNCIA DE GESTÃO")

    def test_encaminhamento_sem_nome(self):
        self.assertEqual(
            _destino_cre_encaminhamento("CRE-CENTRALIZADA", "-"),
            "unidade de lotação",
        )
        self.assertEqual(
            _destino_cre_encaminhamento("Centralizada", ""),
            "unidade de lotação",
        )

    def test_encaminhamento_cidade(self):
        texto = _destino_cre_encaminhamento(
            "COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE GOIÂNIA", "ESCOLA",
        )
        self.assertEqual(texto, "COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE GOIÂNIA")

    def test_encaminhamento_sem_regional(self):
        self.assertEqual(
            _destino_cre_encaminhamento("-", "ESCOLA"),
            "Coordenação Regional de Educação de jurisdição",
        )

    def test_intermedio_centralizada_e_cidade(self):
        self.assertEqual(
            _trecho_intermedio_concessorio("CENTRALIZADA", "SUPLIC"),
            "da unidade de lotação SUPLIC",
        )
        self.assertEqual(
            _trecho_intermedio_concessorio("CENTRALIZADA", None),
            "da unidade de lotação",
        )
        self.assertEqual(
            _trecho_intermedio_concessorio("CRE-GOIÂNIA", "ESCOLA"),
            "da Coordenação Regional de Educação de jurisdição",
        )

    def test_indeferido_e_ciencia(self):
        self.assertEqual(
            _formatar_nome_cre("CENTRALIZADA", "indeferido_professor", "GABINETE"),
            "unidade de lotação GABINETE",
        )
        self.assertEqual(
            _formatar_nome_cre("CENTRALIZADA", "ciencia_sem_direito", "-"),
            "unidade de lotação",
        )
        self.assertEqual(
            _formatar_nome_cre("CRE-ANÁPOLIS", "prorrogacao_sem_saldo", "ESCOLA"),
            "Coordenação Regional de Educação de ANÁPOLIS",
        )
        self.assertEqual(
            _formatar_nome_cre("CRE-ANÁPOLIS", "indeferido_administrativo"),
            "Coordenação Regional de Educação de ANÁPOLIS",
        )


if __name__ == "__main__":
    unittest.main()
