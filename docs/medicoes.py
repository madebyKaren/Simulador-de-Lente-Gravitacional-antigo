"""Procedimentos de medição usados no Capítulo de Resultados do TCC.

Usa diretamente o núcleo de cálculo do simulador (sem interface gráfica),
com a malha de 800 x 800 pixels e campo de visão de 10 segundos de arco.

Massa pontual (Tabelas de resultados do TCC):
  1) raio do anel medido x raio de Einstein analítico para quatro massas;
  2) posições das duas imagens para a fonte deslocada no eixo x.
Esfera Isotérmica Singular (SIS):
  3) raio do anel medido x analítico para quatro dispersões de velocidades;
  4) posições das imagens (duas dentro do raio de Einstein, uma fora dele).

Uso (na pasta do projeto):  python docs/medicoes.py
Os números também são gravados em docs/medicoes_resultados.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.equacoes import MODELO_SIS, SimuladorLente  # noqa: E402
from render.ray_tracing import MotorRenderizacao      # noqa: E402

MASSA_SOLAR_KG = 1.989e30
ARCSEC = np.pi / (180 * 3600)           # 1 segundo de arco em radianos
Z_L, Z_S = 0.5, 2.0
N, FOV = 800, 10.0
PASSO = FOV / (N - 1)                   # espaçamento da malha (arcsec/pixel)
motor = MotorRenderizacao(N, N, FOV)


def raio_medido(lente, sigma_arcsec=0.2):
    """Mediana da distância ao centro dos pixels com intensidade > 250."""
    imagem = motor.renderizar_frame(lente, 0.0, 0.0, sigma_arcsec * ARCSEC)  # fonte alinhada
    return float(np.median(motor.raio[imagem > 250]))


def maximos_por_metade(lente, beta_arcsec, sigma_arcsec=0.05):
    """Coordenada theta_x do pixel mais intenso em cada metade da imagem.
    Retorna (theta_x na metade direita, theta_x na metade esquerda ou None)."""
    imagem = motor.renderizar_frame(lente, beta_arcsec * ARCSEC, 0.0,
                                    sigma_arcsec * ARCSEC).astype(float)
    direita = np.where(motor.theta_x > 0, imagem, -1)
    esquerda = np.where(motor.theta_x < 0, imagem, -1)
    ip = np.unravel_index(np.argmax(direita), imagem.shape)
    im = np.unravel_index(np.argmax(esquerda), imagem.shape)
    tp = motor.theta_x[ip] / ARCSEC
    tm = motor.theta_x[im] / ARCSEC if esquerda[im] > 0 else None
    return float(tp), (None if tm is None else float(tm))


resultados = {"malha": {"N": N, "fov_arcsec": FOV, "passo_arcsec": PASSO}}

# --------------------------------------------------------------------
# 1) Massa pontual: raio de Einstein em função da massa
# --------------------------------------------------------------------
print("MASSA PONTUAL — raio de Einstein em função da massa")
print("Massa (1e12 Msol) | thetaE analítico | thetaE medido | erro (%)")
linhas, massas, medidos = [], [], []
for m in (0.5, 1.0, 2.0, 4.0):
    lente = SimuladorLente(m * 1e12 * MASSA_SOLAR_KG, Z_L, Z_S)
    medido = raio_medido(lente)
    erro = (medido - lente.theta_E) / lente.theta_E * 100
    massas.append(m)
    medidos.append(medido / ARCSEC)
    linhas.append({"massa_1e12_msol": m, "thetaE_analitico": lente.theta_E / ARCSEC,
                   "thetaE_medido": medido / ARCSEC, "erro_percentual": erro})
    print(f"{m:17.1f} | {lente.theta_E / ARCSEC:16.4f} | {medido / ARCSEC:13.4f} | {erro:8.4f}")
expoente = float(np.polyfit(np.log(massas), np.log(medidos), 1)[0])
print(f"Expoente ajustado de thetaE em função de M: {expoente:.4f} (esperado: 0,5)")
resultados["pontual_massa"] = {"linhas": linhas, "expoente": expoente}

# --------------------------------------------------------------------
# 2) Massa pontual: posições das imagens em função do desalinhamento
# --------------------------------------------------------------------
lente = SimuladorLente(1.0e12 * MASSA_SOLAR_KG, Z_L, Z_S)
tE = lente.theta_E / ARCSEC
print(f"\nMASSA PONTUAL — posições das imagens (thetaE = {tE:.4f} arcsec, sigma = 0,05\")")
print("beta | theta+ analítico | theta+ medido | theta- analítico | theta- medido")
linhas, maior_dif = [], 0.0
for beta in (0.25, 0.50, 1.00, 1.50, 2.00, 2.50, 3.00):
    raiz = np.sqrt(beta ** 2 + 4 * tE ** 2)
    tp_an, tm_an = (beta + raiz) / 2, (beta - raiz) / 2
    tp_med, tm_med = maximos_por_metade(lente, beta)
    maior_dif = max(maior_dif, abs(tp_med - tp_an), abs(tm_med - tm_an))
    linhas.append({"beta": beta, "theta_mais_analitico": tp_an, "theta_mais_medido": tp_med,
                   "theta_menos_analitico": tm_an, "theta_menos_medido": tm_med})
    print(f"{beta:4.2f} | {tp_an:16.4f} | {tp_med:13.4f} | {tm_an:16.4f} | {tm_med:13.4f}")
print(f"Maior diferença absoluta: {maior_dif:.4f} arcsec (espaçamento da malha: {PASSO:.5f} arcsec)")
resultados["pontual_posicoes"] = {"thetaE": tE, "linhas": linhas, "maior_diferenca": maior_dif}

# --------------------------------------------------------------------
# 3) SIS: raio de Einstein em função da dispersão de velocidades
# --------------------------------------------------------------------
print("\nSIS — raio de Einstein em função da dispersão de velocidades")
print("sigma_v (km/s) | thetaE analítico | thetaE medido | erro (%)")
linhas, sigmas, medidos = [], [], []
for sv in (200.0, 250.0, 300.0, 350.0):
    lente = SimuladorLente(0.0, Z_L, Z_S, modelo=MODELO_SIS, sigma_v=sv)
    medido = raio_medido(lente)
    erro = (medido - lente.theta_E) / lente.theta_E * 100
    sigmas.append(sv)
    medidos.append(medido / ARCSEC)
    linhas.append({"sigma_v_km_s": sv, "thetaE_analitico": lente.theta_E / ARCSEC,
                   "thetaE_medido": medido / ARCSEC, "erro_percentual": erro})
    print(f"{sv:14.0f} | {lente.theta_E / ARCSEC:16.4f} | {medido / ARCSEC:13.4f} | {erro:8.4f}")
expoente = float(np.polyfit(np.log(sigmas), np.log(medidos), 1)[0])
print(f"Expoente ajustado de thetaE em função de sigma_v: {expoente:.4f} (esperado: 2)")
resultados["sis_sigma_v"] = {"linhas": linhas, "expoente": expoente}

# --------------------------------------------------------------------
# 4) SIS: posições das imagens (theta+ = beta + thetaE, theta- = beta - thetaE)
# --------------------------------------------------------------------
lente = SimuladorLente(0.0, Z_L, Z_S, modelo=MODELO_SIS, sigma_v=300.0)
tE = lente.theta_E / ARCSEC
print(f"\nSIS — posições das imagens (sigma_v = 300 km/s, thetaE = {tE:.4f} arcsec, sigma = 0,05\")")
print("beta | theta+ analítico | theta+ medido | theta- analítico | theta- medido")
linhas, maior_dif = [], 0.0
for beta in (0.25, 0.50, 1.00, 1.50, 2.00):
    tp_an = beta + tE
    tm_an = beta - tE if beta < tE else None       # fora do raio de Einstein: uma imagem
    tp_med, tm_med = maximos_por_metade(lente, beta)
    maior_dif = max(maior_dif, abs(tp_med - tp_an))
    if tm_an is not None and tm_med is not None:
        maior_dif = max(maior_dif, abs(tm_med - tm_an))
    linhas.append({"beta": beta, "theta_mais_analitico": tp_an, "theta_mais_medido": tp_med,
                   "theta_menos_analitico": tm_an, "theta_menos_medido": tm_med})
    fmt = lambda v: f"{v:16.4f}" if v is not None else f"{'(não existe)':>16}"
    print(f"{beta:4.2f} | {tp_an:16.4f} | {tp_med:13.4f} | {fmt(tm_an)} | "
          f"{(f'{tm_med:13.4f}' if tm_med is not None else f'{chr(8212):>13}')}")
print(f"Maior diferença absoluta: {maior_dif:.4f} arcsec (espaçamento da malha: {PASSO:.5f} arcsec)")
resultados["sis_posicoes"] = {"thetaE": tE, "linhas": linhas, "maior_diferenca": maior_dif}

saida = ROOT / "docs" / "medicoes_resultados.json"
saida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"\nResultados gravados em {saida.relative_to(ROOT)}")
