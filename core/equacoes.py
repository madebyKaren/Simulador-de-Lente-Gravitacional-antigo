import numpy as np

from core.cosmologia import calcular_distancia

# Constantes físicas no SI
G = 6.67430e-11
C = 299792458

# Modelos de distribuição de massa disponíveis
MODELO_PONTUAL = "pontual"
MODELO_SIS = "sis"
MODELOS = (MODELO_PONTUAL, MODELO_SIS)


def raio_einstein_pontual(massa, Dl, Ds, Dls):
    """Raio de Einstein da lente de massa pontual (rad).
    massa -> massa da lente em kg
    Dl, Ds, Dls -> distâncias de diâmetro angular em metros
    """
    return np.sqrt((4 * G * massa / C**2) * (Dls / (Dl * Ds)))


def raio_einstein_sis(sigma_v_km_s, Ds, Dls):
    """Raio de Einstein da Esfera Isotérmica Singular (rad).
    sigma_v_km_s -> dispersão de velocidades unidimensional em km/s
    Ds, Dls -> distâncias de diâmetro angular em metros
    theta_E = 4 pi (sigma_v / c)^2 Dls / Ds
    """
    sigma_v = sigma_v_km_s * 1e3
    return 4 * np.pi * (sigma_v / C) ** 2 * (Dls / Ds)


class SimuladorLente:
    def __init__(self, massa_lente, z_l, z_s, modelo=MODELO_PONTUAL, sigma_v=250.0):
        '''
        massa_lente -> massa da lente em kg (usada no modelo pontual)
        z_l, z_s -> redshifts da lente e da fonte
        modelo -> "pontual" (massa pontual) ou "sis" (Esfera Isotérmica Singular)
        sigma_v -> dispersão de velocidades em km/s (usada no modelo SIS)
        '''
        if modelo not in MODELOS:
            raise ValueError(f"Modelo desconhecido: {modelo!r}")
        self.z_l, self.z_s = z_l, z_s
        self.M = massa_lente
        self.sigma_v = sigma_v
        self.modelo = modelo
        self.Dl, self.Ds, self.Dls = calcular_distancia(z_l, z_s)
        self.calcular_raio_einstein()

    def calcular_raio_einstein(self):
        """Recalcula theta_E de acordo com o modelo de massa selecionado."""
        if self.modelo == MODELO_SIS:
            self.theta_E = raio_einstein_sis(self.sigma_v, self.Ds, self.Dls)
        else:
            self.theta_E = raio_einstein_pontual(self.M, self.Dl, self.Ds, self.Dls)

    def atualizar_parametros(self, massa_lente=None, z_l=None, z_s=None,
                             sigma_v=None, modelo=None):
        atualizar = False

        if massa_lente is not None:
            self.M = massa_lente
            atualizar = True

        if sigma_v is not None:
            self.sigma_v = sigma_v
            atualizar = True

        if modelo is not None:
            if modelo not in MODELOS:
                raise ValueError(f"Modelo desconhecido: {modelo!r}")
            self.modelo = modelo
            atualizar = True

        if z_l is not None and z_s is not None:
            self.Dl, self.Ds, self.Dls = calcular_distancia(z_l, z_s)
            self.z_l, self.z_s = z_l, z_s
            atualizar = True

        # Recalcula o raio de Einstein se qualquer parâmetro for alterado
        if atualizar:
            self.calcular_raio_einstein()

    def equacao_lente_inversa(self, theta_x, theta_y):
        """
        Aplica a Equação da Lente vetorizada para um grid 2D de observação
        theta_x -> Matriz NumPy com coordenadas X do plano da imagem
        theta_y -> Matriz NumPy com coordenadas Y do plano da imagem
        return -> Matrizes beta_x, beta_y mapeadas no plano da fonte
        """
        # Distância radial de cada pixel até o centro (0,0)
        theta_norm = np.hypot(theta_x, theta_y)

        # Tratamento da singularidade central para evitar divisão por zero
        # Substitui 0 por um valor infinitamente pequeno
        theta_norm_seguro = np.where(theta_norm == 0, 1e-10, theta_norm)

        # Módulo do ângulo de deflexão reduzido
        if self.modelo == MODELO_SIS:
            # SIS: módulo constante, igual ao raio de Einstein
            deflexao_mag = self.theta_E
        else:
            # Massa pontual: theta_E^2 / |theta|
            deflexao_mag = (self.theta_E**2) / theta_norm_seguro

        # Decomposição vetorial do ângulo de deflexão (direção radial)
        alpha_x = deflexao_mag * (theta_x / theta_norm_seguro)
        alpha_y = deflexao_mag * (theta_y / theta_norm_seguro)

        # Equação da Lente
        beta_x = theta_x - alpha_x
        beta_y = theta_y - alpha_y

        return beta_x, beta_y
