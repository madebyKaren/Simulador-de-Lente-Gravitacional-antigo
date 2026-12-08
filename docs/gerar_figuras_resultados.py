"""Gera as figuras de imagens simuladas usadas no TCC, sem abrir a janela.

Usa o mesmo motor da interface (SimuladorLente + MotorRenderizacao), com a
malha de 800 x 800 pixels e campo de visão de 10 segundos de arco, e grava
em docs/figuras/simulador/ com os nomes que o texto do TCC espera:

    anel_pontual_modos.png      Figura 10  estado inicial, telescópio e infravermelho
    anel_pontual_massas.png     Figura 11  quatro massas, fonte alinhada
    desalinhamento_pontual.png  Figura 13  massa pontual, quatro posições da fonte
    anel_sis_sigma_v.png        Figura 15  quatro dispersões de velocidades, fonte alinhada
    desalinhamento_sis.png      Figura 17  SIS, quatro posições da fonte
    comparacao_modelos.png      Figura 19  massa pontual (acima) x SIS (abaixo)
    interface_sis.png           Figura 9   janela do simulador (opção --interface)

As Figuras 16 e 18 (gráficos) vêm de docs/gerar_graficos.py.

Uso (na pasta do projeto):
    python docs/gerar_figuras_resultados.py
    python docs/gerar_figuras_resultados.py --modo inferno   # figuras em falsa cor
    python docs/gerar_figuras_resultados.py --interface      # também a captura da janela
    python docs/gerar_figuras_resultados.py --sem-guia       # sem o círculo tracejado de theta_E
"""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.equacoes import C, G, MODELO_SIS, SimuladorLente  # noqa: E402
from render.ray_tracing import MotorRenderizacao            # noqa: E402

SAIDA = ROOT / "docs" / "figuras" / "simulador"
MASSA_SOLAR_KG = 1.989e30        # mesmo valor de ui/janela.py
ARCSEC = np.pi / (180 * 3600)    # 1 segundo de arco em radianos
Z_L, Z_S = 0.5, 2.0
N, FOV = 800, 10.0
SIGMA_FONTE = 0.2                # tamanho da fonte, em arcsec

# ---------------------------------------------------------------------------
# Parâmetros de cada figura. Ajuste aqui para coincidir com o texto do TCC.
# ---------------------------------------------------------------------------
# Estado inicial da janela: main.py usa 2,0e42 kg, e o controle de massa (passo de
# 1e10 Msol) o arredonda para 101e10 Msol = 1,01e12 Msol, valor citado no texto.
MASSA_INICIAL_KG = 101 * 1e10 * MASSA_SOLAR_KG
MASSAS = (0.5, 1.0, 2.0, 4.0)             # Figura 11, em 1e12 Msol
SIGMAS_V = (200.0, 250.0, 300.0, 350.0)   # Figura 15, em km/s
MASSA_DESALINHAMENTO = 1.0                # Figura 13, em 1e12 Msol
BETAS_PONTUAL = (0.0, 0.5, 1.0, 2.0)      # Figura 13, em arcsec
SIGMA_V_DESALINHAMENTO = 300.0            # Figura 17, em km/s
BETAS_SIS = (0.5, 1.0, 1.5, 2.0)          # Figura 17, em arcsec (theta_E = 1,64")
SIGMA_V_COMPARACAO = 300.0                # Figura 19, em km/s
FRACOES_COMPARACAO = (0.5, 0.9, 1.3)      # Figura 19, beta em unidades de theta_E

DPI = 300
LARGURA = 6.3                             # polegadas (~16 cm, mancha do texto)

plt.rcParams.update({
    "font.family": "serif", "mathtext.fontset": "stix", "font.size": 10,
    "axes.formatter.use_locale": False,
})

motor = MotorRenderizacao(N, N, FOV)
LUT_INFERNO = (plt.get_cmap("inferno")(np.linspace(0, 1, 256))[:, :3] * 255).astype(np.uint8)


def virgula(x, casas=2, matematica=True):
    """Número com vírgula decimal; dentro do modo matemático, a vírgula vai entre chaves."""
    texto = f"{x:.{casas}f}"
    return texto.replace(".", "{,}" if matematica else ",")


def pontual(massa_1e12):
    return SimuladorLente(massa_1e12 * 1e12 * MASSA_SOLAR_KG, Z_L, Z_S)


def sis(sigma_v):
    return SimuladorLente(0.0, Z_L, Z_S, modelo=MODELO_SIS, sigma_v=sigma_v)


def imagem(lente, beta_arcsec, modo):
    """Mesmo caminho da interface: frame da equação da lente e, se for o caso, o telescópio."""
    frame = motor.renderizar_frame(lente, beta_arcsec * ARCSEC, 0.0, SIGMA_FONTE * ARCSEC)
    if modo == "inferno":
        return LUT_INFERNO[frame]
    return motor.renderizar_telescopio(lente, frame)


def painel(ax, img, titulo, theta_e_arcsec, guia):
    meio = FOV / 2
    ax.imshow(img, origin="lower", extent=(-meio, meio, -meio, meio), interpolation="nearest")
    if guia:
        ax.add_patch(plt.Circle((0, 0), theta_e_arcsec, fill=False, ls="--", lw=0.8,
                                color="white", alpha=0.85))
    ax.set_title(titulo, fontsize=10)
    ticks = [-4, -2, 0, 2, 4]
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels([str(t).replace("-", "−") for t in ticks])
    ax.set_yticklabels([str(t).replace("-", "−") for t in ticks])


def rotular(eixos, rotulo_linhas=None):
    """Rótulos de eixo só nas bordas externas da grade de painéis."""
    linhas, colunas = eixos.shape
    for c in range(colunas):
        eixos[linhas - 1, c].set_xlabel(r"$\theta_x$ (arcsec)")
    for r in range(linhas):
        ylabel = r"$\theta_y$ (arcsec)"
        if rotulo_linhas:
            ylabel = rotulo_linhas[r] + "\n" + ylabel
        eixos[r, 0].set_ylabel(ylabel)
    for r in range(linhas):
        for c in range(colunas):
            if c > 0:
                eixos[r, c].set_yticklabels([])
            if r < linhas - 1:
                eixos[r, c].set_xticklabels([])


def salvar(fig, nome):
    SAIDA.mkdir(parents=True, exist_ok=True)
    caminho = SAIDA / nome
    fig.savefig(caminho, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print("gravado:", caminho.relative_to(ROOT))


def figura_modos(guia):
    """Figura 10: estado inicial (massa pontual, fonte alinhada) nos dois modos."""
    lente = SimuladorLente(MASSA_INICIAL_KG, Z_L, Z_S)
    t_e = lente.theta_E / ARCSEC
    massa = MASSA_INICIAL_KG / MASSA_SOLAR_KG / 1e12
    print(f"  estado inicial: M = {massa:.3f}e12 Msol, theta_E = {t_e:.4f} arcsec")
    fig, eixos = plt.subplots(1, 2, figsize=(LARGURA, 3.5), squeeze=False)
    nomes = (("telescopio", "Visão do telescópio"), ("inferno", "Paleta inferno"))
    for ax, (modo, titulo) in zip(eixos[0], nomes):
        painel(ax, imagem(lente, 0.0, modo), titulo, t_e, guia)
    rotular(eixos)
    salvar(fig, "anel_pontual_modos.png")


def figura_grade(nome, lentes_e_titulos, betas, modo, guia):
    """Grade 2 x 2 com uma imagem por (lente, beta)."""
    fig, eixos = plt.subplots(2, 2, figsize=(LARGURA, 6.4), squeeze=False)
    for ax, (lente, titulo), beta in zip(eixos.flat, lentes_e_titulos, betas):
        painel(ax, imagem(lente, beta, modo), titulo, lente.theta_E / ARCSEC, guia)
    rotular(eixos)
    fig.tight_layout()
    salvar(fig, nome)


def figura_massas(modo, guia):
    """Figura 11: quatro massas, fonte alinhada."""
    itens = []
    for m in MASSAS:
        lente = pontual(m)
        itens.append((lente, rf"$M={virgula(m, 1)}\times10^{{12}}\,M_\odot$"
                             rf" · $\theta_E={virgula(lente.theta_E / ARCSEC)}$″"))
    figura_grade("anel_pontual_massas.png", itens, (0.0,) * 4, modo, guia)


def figura_desalinhamento_pontual(modo, guia):
    """Figura 13: massa pontual, quatro posições da fonte."""
    lente = pontual(MASSA_DESALINHAMENTO)
    itens = [(lente, rf"$\beta={virgula(b)}$″") for b in BETAS_PONTUAL]
    figura_grade("desalinhamento_pontual.png", itens, BETAS_PONTUAL, modo, guia)


def figura_sigma_v(modo, guia):
    """Figura 15: quatro dispersões de velocidades, fonte alinhada."""
    itens = []
    for sv in SIGMAS_V:
        lente = sis(sv)
        itens.append((lente, rf"$\sigma_v={sv:.0f}$ km/s"
                             rf" · $\theta_E={virgula(lente.theta_E / ARCSEC)}$″"))
    figura_grade("anel_sis_sigma_v.png", itens, (0.0,) * 4, modo, guia)


def figura_desalinhamento_sis(modo, guia):
    """Figura 17: SIS, quatro posições da fonte."""
    lente = sis(SIGMA_V_DESALINHAMENTO)
    itens = [(lente, rf"$\beta={virgula(b)}$″") for b in BETAS_SIS]
    figura_grade("desalinhamento_sis.png", itens, BETAS_SIS, modo, guia)


def figura_comparacao(modo, guia):
    """Figura 19: massa pontual (acima) e SIS (abaixo) com o mesmo theta_E."""
    lente_sis = sis(SIGMA_V_COMPARACAO)
    # Massa pontual com o mesmo raio de Einstein: M = theta_E^2 c^2 Dl Ds / (4 G Dls)
    massa_kg = lente_sis.theta_E ** 2 * C ** 2 * lente_sis.Dl * lente_sis.Ds / (4 * G * lente_sis.Dls)
    lente_pontual = SimuladorLente(massa_kg, Z_L, Z_S)
    t_e = lente_sis.theta_E / ARCSEC
    print(f"  comparação: theta_E = {t_e:.4f} arcsec, M equivalente = "
          f"{massa_kg / MASSA_SOLAR_KG:.4e} Msol")
    fig, eixos = plt.subplots(2, 3, figsize=(LARGURA, 4.6), squeeze=False)
    for linha, lente in enumerate((lente_pontual, lente_sis)):
        for coluna, fracao in enumerate(FRACOES_COMPARACAO):
            ax = eixos[linha, coluna]
            titulo = rf"$\beta={virgula(fracao, 1)}\,\theta_E$" if linha == 0 else ""
            painel(ax, imagem(lente, fracao * t_e, modo), titulo, t_e, guia)
    rotular(eixos, rotulo_linhas=("Massa pontual", "SIS"))
    fig.tight_layout()
    salvar(fig, "comparacao_modelos.png")


def captura_interface():
    """Figura 9: janela com a SIS, sigma_v = 250 km/s e a fonte em x = 0,83 arcsec."""
    from PyQt6.QtWidgets import QApplication
    from ui.janela import JanelaSimulador

    app = QApplication.instance() or QApplication(sys.argv)
    lente = SimuladorLente(MASSA_INICIAL_KG, Z_L, Z_S, modelo=MODELO_SIS, sigma_v=250.0)
    # 40 passos do controle (1e-7 rad por passo) = 0,825 arcsec, mostrado como 0,83
    janela = JanelaSimulador(motor, lente, 40e-7, 0.0, SIGMA_FONTE * ARCSEC)
    janela.resize(1440, 900)
    janela.show()
    janela.atualizar_render()
    for _ in range(10):
        app.processEvents()
    SAIDA.mkdir(parents=True, exist_ok=True)
    caminho = SAIDA / "interface_sis.png"
    janela.grab().save(str(caminho))
    print("gravado:", caminho.relative_to(ROOT))
    janela.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--modo", choices=("telescopio", "inferno"), default="telescopio",
                        help="aparência das imagens (a Figura 10 mostra sempre os dois)")
    parser.add_argument("--sem-guia", action="store_true",
                        help="não desenha o círculo tracejado de raio theta_E")
    parser.add_argument("--interface", action="store_true",
                        help="também grava a captura da janela (Figura 9; exige PyQt6)")
    args = parser.parse_args()
    guia = not args.sem_guia

    figura_modos(guia)
    figura_massas(args.modo, guia)
    figura_desalinhamento_pontual(args.modo, guia)
    figura_sigma_v(args.modo, guia)
    figura_desalinhamento_sis(args.modo, guia)
    figura_comparacao(args.modo, guia)
    if args.interface:
        captura_interface()


if __name__ == "__main__":
    main()
