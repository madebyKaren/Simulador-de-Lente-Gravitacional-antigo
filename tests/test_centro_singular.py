"""Tratamento do pixel central (centro singular da lente) em resoluções ímpares."""
import unittest

import numpy as np
from core.equacoes import MODELO_SIS, SimuladorLente
from render.gerador_fonte import perfil_gaussiano
from render.ray_tracing import MotorRenderizacao

ARCSEC = np.pi / (180 * 3600)


def lentes():
    return (("pontual", SimuladorLente(1e12 * 1.989e30, 0.5, 2)),
            ("sis", SimuladorLente(0.0, 0.5, 2, modelo=MODELO_SIS, sigma_v=300)))


def sem_mascara(motor, lente, bx, by, sigma):
    """Imagem calculada sem o tratamento do centro, para comparação."""
    beta_x, beta_y = lente.equacao_lente_inversa(motor.theta_x, motor.theta_y)
    return perfil_gaussiano(beta_x, beta_y, bx, by, sigma)


class CentroSingularTests(unittest.TestCase):
    def test_resolucao_impar_apaga_so_o_pixel_central(self):
        motor = MotorRenderizacao(401, 401, 10)
        self.assertEqual(int(motor.centro_singular.sum()), 1)
        for nome, lente in lentes():
            with self.subTest(modelo=nome):
                frame = motor.renderizar_frame(lente, 0.0, 0.0, 0.2 * ARCSEC)
                bruto = sem_mascara(motor, lente, 0.0, 0.0, 0.2 * ARCSEC)
                self.assertEqual(bruto[200, 200], 255)      # artefato sem o tratamento
                self.assertEqual(frame[200, 200], 0)        # centro apagado
                fora = ~motor.centro_singular
                np.testing.assert_array_equal(frame[fora], bruto[fora])

    def test_anel_preservado_em_resolucao_impar(self):
        motor = MotorRenderizacao(401, 401, 10)
        for nome, lente in lentes():
            with self.subTest(modelo=nome):
                frame = motor.renderizar_frame(lente, 0.0, 0.0, 0.2 * ARCSEC)
                raio = motor.raio[frame > 250]
                self.assertGreater(raio.size, 0)
                self.assertGreater(raio.min(), 0.5 * lente.theta_E)
                self.assertAlmostEqual(np.median(raio) / lente.theta_E, 1, delta=0.02)

    def test_resolucao_par_nao_muda(self):
        motor = MotorRenderizacao(400, 400, 10)
        self.assertFalse(motor.centro_singular.any())
        for nome, lente in lentes():
            with self.subTest(modelo=nome):
                frame = motor.renderizar_frame(lente, 0.3 * ARCSEC, -0.1 * ARCSEC, 0.2 * ARCSEC)
                bruto = sem_mascara(motor, lente, 0.3 * ARCSEC, -0.1 * ARCSEC, 0.2 * ARCSEC)
                np.testing.assert_array_equal(frame, bruto)


if __name__ == "__main__":
    unittest.main()
