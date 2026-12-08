"""Gera os gráficos dos resultados a partir dos números medidos.

Lê docs/medicoes_resultados.json (gerado por docs/medicoes.py) e
docs/evidencias_tecnicas.json (gerado por docs/coletar_evidencias.py)
e grava os gráficos em docs/figuras/graficos/.

Uso (na pasta do projeto):
    python docs/medicoes.py
    python docs/coletar_evidencias.py
    python docs/gerar_graficos.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SAIDA = DOCS / "figuras" / "graficos"
SAIDA.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "mathtext.fontset": "stix", "font.size": 11,
    "axes.formatter.use_locale": False, "axes.grid": True, "grid.alpha": 0.3,
})


def virgula(ax):
    """Usa vírgula como separador decimal nos eixos."""
    for eixo in (ax.xaxis, ax.yaxis):
        eixo.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda v, _: f"{v:g}".replace(".", ",").replace("-", "\u2212")))


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(SAIDA / nome, dpi=200)
    plt.close(fig)
    print("gravado:", (SAIDA / nome).relative_to(ROOT))


med = json.loads((DOCS / "medicoes_resultados.json").read_text(encoding="utf-8"))

# 1) Massa pontual: raio de Einstein x massa
linhas = med["pontual_massa"]["linhas"]
m = np.array([l["massa_1e12_msol"] for l in linhas])
fig, ax = plt.subplots(figsize=(6.4, 4.2))
mm = np.linspace(m.min() * 0.9, m.max() * 1.05, 200)
k = linhas[0]["thetaE_analitico"] / np.sqrt(m[0])
ax.plot(mm, k * np.sqrt(mm), "-", label=r"Analítico ($\theta_E \propto \sqrt{M}$)")
ax.plot(m, [l["thetaE_medido"] for l in linhas], "o", label="Medido na imagem")
ax.set_xlabel(r"Massa da lente ($10^{12}\,M_\odot$)")
ax.set_ylabel(r"Raio de Einstein $\theta_E$ (arcsec)")
ax.legend(); virgula(ax)
salvar(fig, "grafico_massa_raio_einstein.png")

# 2) Massa pontual: posições das imagens x beta
linhas = med["pontual_posicoes"]["linhas"]
tE = med["pontual_posicoes"]["thetaE"]
b = np.array([l["beta"] for l in linhas])
bb = np.linspace(0, b.max() * 1.05, 200)
raiz = np.sqrt(bb ** 2 + 4 * tE ** 2)
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(bb, (bb + raiz) / 2, "-", color="C0", label=r"$\theta_+$ analítico")
ax.plot(bb, (bb - raiz) / 2, "-", color="C1", label=r"$\theta_-$ analítico")
ax.plot(b, [l["theta_mais_medido"] for l in linhas], "o", color="C0", label=r"$\theta_+$ medido")
ax.plot(b, [l["theta_menos_medido"] for l in linhas], "s", color="C1", label=r"$\theta_-$ medido")
ax.axhline(0, color="k", lw=0.6)
ax.set_xlabel(r"Posição angular da fonte $\beta$ (arcsec)")
ax.set_ylabel(r"Posição da imagem $\theta$ (arcsec)")
ax.legend(ncol=2, fontsize=9); virgula(ax)
salvar(fig, "grafico_posicoes_imagens.png")

# 3) SIS: raio de Einstein x dispersão de velocidades
linhas = med["sis_sigma_v"]["linhas"]
s = np.array([l["sigma_v_km_s"] for l in linhas])
ss = np.linspace(s.min() * 0.9, s.max() * 1.05, 200)
k = linhas[0]["thetaE_analitico"] / s[0] ** 2
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(ss, k * ss ** 2, "-", label=r"Analítico ($\theta_E \propto \sigma_v^2$)")
ax.plot(s, [l["thetaE_medido"] for l in linhas], "o", label="Medido na imagem")
ax.set_xlabel(r"Dispersão de velocidades $\sigma_v$ (km/s)")
ax.set_ylabel(r"Raio de Einstein $\theta_E$ (arcsec)")
ax.legend(); virgula(ax)
salvar(fig, "grafico_sis_raio_sigma_v.png")

# 4) SIS: posições das imagens x beta
linhas = med["sis_posicoes"]["linhas"]
tE = med["sis_posicoes"]["thetaE"]
b = np.array([l["beta"] for l in linhas])
bb = np.linspace(0, b.max() * 1.05, 200)
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(bb, bb + tE, "-", color="C0", label=r"$\theta_+ = \beta + \theta_E$")
dentro = bb < tE
ax.plot(bb[dentro], bb[dentro] - tE, "-", color="C1", label=r"$\theta_- = \beta - \theta_E$")
ax.plot(b, [l["theta_mais_medido"] for l in linhas], "o", color="C0", label=r"$\theta_+$ medido")
bm = [l["beta"] for l in linhas if l["theta_menos_medido"] is not None]
tm = [l["theta_menos_medido"] for l in linhas if l["theta_menos_medido"] is not None]
ax.plot(bm, tm, "s", color="C1", label=r"$\theta_-$ medido")
ax.axvline(tE, color="0.4", ls="--", lw=0.8)
ax.text(tE, ax.get_ylim()[0] * 0.9, r" $\beta = \theta_E$", color="0.3", fontsize=9)
ax.axhline(0, color="k", lw=0.6)
ax.set_xlabel(r"Posição angular da fonte $\beta$ (arcsec)")
ax.set_ylabel(r"Posição da imagem $\theta$ (arcsec)")
ax.legend(ncol=2, fontsize=9); virgula(ax)
salvar(fig, "grafico_sis_posicoes_imagens.png")

# 5) Desempenho: tempo x número de pixels
evid = DOCS / "evidencias_tecnicas.json"
if evid.exists():
    bench = json.loads(evid.read_text(encoding="utf-8"))["benchmarks"]
    px = np.array([b["resolucao"] ** 2 for b in bench]) / 1e6
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(px, [b["mediana_ms"] for b in bench], "o-", label="Mediana")
    ax.plot(px, [b["p95_ms"] for b in bench], "s--", label="Percentil 95")
    for b, x in zip(bench, px):
        ax.annotate(f"{b['resolucao']}×{b['resolucao']}", (x, b["mediana_ms"]),
                    textcoords="offset points", xytext=(0, -20), ha="center", fontsize=9)
    ax.margins(x=0.15, y=0.15)   # folga para os rótulos não tocarem as bordas
    ax.set_xlabel("Número de pixels (milhões)")
    ax.set_ylabel("Tempo por quadro (ms)")
    ax.legend(); virgula(ax)
    salvar(fig, "grafico_desempenho_resolucao.png")
