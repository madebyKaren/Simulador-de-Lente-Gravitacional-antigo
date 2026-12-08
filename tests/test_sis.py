"""Testes do modelo de Esfera Isotérmica Singular (SIS)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import unittest
import numpy as np
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from core.equacoes import C, MODELO_PONTUAL, MODELO_SIS, SimuladorLente
from core.geometria import calcular_geometria, imagens_sis
from render.ray_tracing import MotorRenderizacao
from ui.janela import JanelaSimulador

ARCSEC = np.pi / (180 * 3600)


class ModeloSISTests(unittest.TestCase):
    def setUp(self):
        self.lente = SimuladorLente(2e42, 0.5, 2, modelo=MODELO_SIS, sigma_v=250)

    def test_raio_de_einstein_sis(self):
        # theta_E = 4 pi (sigma_v / c)^2 Dls / Ds
        esperado = 4 * np.pi * (250e3 / C) ** 2 * self.lente.Dls / self.lente.Ds
        self.assertAlmostEqual(self.lente.theta_E / esperado, 1, places=12)
        self.assertAlmostEqual(self.lente.theta_E / ARCSEC, 1.140, places=2)

    def test_raio_proporcional_ao_quadrado_de_sigma_v(self):
        raio_200 = SimuladorLente(2e42, .5, 2, MODELO_SIS, 200).theta_E
        raio_400 = SimuladorLente(2e42, .5, 2, MODELO_SIS, 400).theta_E
        self.assertAlmostEqual(raio_400 / raio_200, 4)

    def test_massa_nao_altera_sis(self):
        raio = self.lente.theta_E
        self.lente.atualizar_parametros(massa_lente=4 * self.lente.M)
        self.assertEqual(self.lente.theta_E, raio)

    def test_troca_de_modelo_recalcula_raio(self):
        pontual = SimuladorLente(2e42, .5, 2).theta_E
        self.lente.atualizar_parametros(modelo=MODELO_PONTUAL)
        self.assertAlmostEqual(self.lente.theta_E / pontual, 1, places=12)
        with self.assertRaises(ValueError):
            self.lente.atualizar_parametros(modelo="nfw")

    def test_deflexao_tem_modulo_constante(self):
        theta = np.array([0.3, 1.0, 2.5, 4.0]) * ARCSEC
        bx, by = self.lente.equacao_lente_inversa(theta, np.zeros_like(theta))
        np.testing.assert_allclose(theta - bx, self.lente.theta_E, rtol=1e-12)
        np.testing.assert_allclose(by, 0)

    def test_centro_finito(self):
        bx, by = self.lente.equacao_lente_inversa(np.array(0.), np.array(0.))
        self.assertEqual((float(bx), float(by)), (0.0, 0.0))


class ImagensSISTests(unittest.TestCase):
    def setUp(self):
        self.lente = SimuladorLente(2e42, 0.5, 2, modelo=MODELO_SIS, sigma_v=250)
        self.tE = self.lente.theta_E

    def test_duas_imagens_dentro_do_raio(self):
        for fracao in (0.1, 0.5, 0.9):
            beta = np.array((fracao * self.tE, 0.0))
            theta = imagens_sis(beta, self.tE)
            self.assertEqual(len(theta), 2)
            np.testing.assert_allclose(theta[:, 0], (beta[0] + self.tE, beta[0] - self.tE))
            # imagens em lados opostos, separadas por 2 theta_E
            self.assertLess(theta[1, 0], 0)
            self.assertAlmostEqual((theta[0, 0] - theta[1, 0]) / self.tE, 2)

    def test_uma_imagem_fora_do_raio(self):
        beta = np.array((1.5 * self.tE, 0.0))
        theta = imagens_sis(beta, self.tE)
        self.assertEqual(len(theta), 1)
        self.assertAlmostEqual(theta[0, 0] / self.tE, 2.5)

    def test_anel_no_alinhamento(self):
        theta = imagens_sis((0, 0), self.tE)
        np.testing.assert_allclose(np.hypot(theta[:, 0], theta[:, 1]), self.tE)

    def test_solucoes_satisfazem_equacao_inversa(self):
        for beta in ((0, 0), (.4 * ARCSEC, -.2 * ARCSEC), (-2 * ARCSEC, ARCSEC)):
            theta = imagens_sis(beta, self.tE)
            bx, by = self.lente.equacao_lente_inversa(theta[:, 0], theta[:, 1])
            np.testing.assert_allclose(bx, beta[0], atol=1e-14)
            np.testing.assert_allclose(by, beta[1], atol=1e-14)

    def test_raios_do_esquema_usam_a_sis(self):
        g = calcular_geometria(self.lente, .5 * ARCSEC, .1 * ARCSEC, .2 * ARCSEC, 6, -3)
        for raio in g.raios:
            np.testing.assert_allclose(raio[2, 1:], g.observador)
            theta = (raio[1, 1:] - (1 - g.fracao_lente) * g.observador) / g.fracao_lente
            beta = np.array(self.lente.equacao_lente_inversa(*theta))
            esperado = raio[0, 1:] + g.observador * (1 / g.fracao_lente - 1)
            np.testing.assert_allclose(beta, esperado, atol=1e-14)


class RenderSISTests(unittest.TestCase):
    def setUp(self):
        self.motor = MotorRenderizacao(400, 400, 10)
        self.lente = SimuladorLente(2e42, 0.5, 2, modelo=MODELO_SIS, sigma_v=300)

    def test_anel_no_raio_de_einstein(self):
        frame = self.motor.renderizar_frame(self.lente, 0, 0, 0.08 * ARCSEC)
        raio = self.motor.raio[frame > 250]
        self.assertGreater(raio.size, 0)
        self.assertAlmostEqual(np.median(raio) / self.lente.theta_E, 1, delta=0.02)

    def test_posicoes_medidas_das_duas_imagens(self):
        tE = self.lente.theta_E
        beta = 0.5 * tE
        frame = self.motor.renderizar_frame(self.lente, beta, 0, 0.03 * ARCSEC).astype(float)
        passo = 10 * ARCSEC / 399
        direita = np.where(self.motor.theta_x > 0, frame, -1)
        esquerda = np.where(self.motor.theta_x < 0, frame, -1)
        tp = self.motor.theta_x[np.unravel_index(np.argmax(direita), frame.shape)]
        tm = self.motor.theta_x[np.unravel_index(np.argmax(esquerda), frame.shape)]
        self.assertLess(abs(tp - (beta + tE)), passo)
        self.assertLess(abs(tm - (beta - tE)), passo)

    def test_fonte_fora_do_raio_tem_uma_imagem(self):
        tE = self.lente.theta_E
        frame = self.motor.renderizar_frame(self.lente, 1.5 * tE, 0, 0.05 * ARCSEC)
        # sem imagem do lado oposto à fonte
        self.assertEqual(frame[self.motor.theta_x < 0].max(), 0)
        self.assertGreater(frame[self.motor.theta_x > 0].max(), 200)


class InterfaceSISTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.janela = JanelaSimulador(
            MotorRenderizacao(240, 240, 10), SimuladorLente(2e42, .5, 2),
            ARCSEC, .5 * ARCSEC, .2 * ARCSEC,
        )

    def tearDown(self):
        self.janela.close()

    def visivel(self, slider):
        return self.janela.form_lente.isRowVisible(self.janela.linhas[slider])

    def test_seletor_troca_modelo_e_controles(self):
        self.assertTrue(self.visivel(self.janela.slider_massa))
        self.assertFalse(self.visivel(self.janela.slider_sigma_v))
        frame = self.janela.frame.copy()
        self.janela.combo_modelo.setCurrentIndex(self.janela.combo_modelo.findData(MODELO_SIS))
        self.assertEqual(self.janela.simulador.modelo, MODELO_SIS)
        self.assertFalse(self.visivel(self.janela.slider_massa))
        self.assertTrue(self.visivel(self.janela.slider_sigma_v))
        self.assertFalse(np.array_equal(frame, self.janela.frame))
        self.assertIn("arcsec", self.janela.valor_einstein.text())

    def test_sigma_v_atualiza_imagem_raio_e_esquema(self):
        self.janela.combo_modelo.setCurrentIndex(self.janela.combo_modelo.findData(MODELO_SIS))
        raio = self.janela.simulador.theta_E
        frame = self.janela.frame.copy()
        raios = self.janela.diagrama.geometria.raios.copy()
        self.janela.slider_sigma_v.setValue(self.janela.slider_sigma_v.value() + 50)
        QTest.qWait(80)
        self.assertGreater(self.janela.simulador.theta_E, raio)
        self.assertFalse(np.array_equal(frame, self.janela.frame))
        self.assertFalse(np.array_equal(raios.shape, self.janela.diagrama.geometria.raios.shape)
                         and np.array_equal(raios, self.janela.diagrama.geometria.raios))

    def test_alinhar_preserva_modelo(self):
        self.janela.combo_modelo.setCurrentIndex(self.janela.combo_modelo.findData(MODELO_SIS))
        self.janela.botao_alinhar.click()
        self.assertEqual(self.janela.simulador.modelo, MODELO_SIS)
        np.testing.assert_array_equal(self.janela.frame, np.fliplr(self.janela.frame))


if __name__ == "__main__":
    unittest.main()
