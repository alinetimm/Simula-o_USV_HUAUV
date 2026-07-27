"""
src/hydro.py — Hidrostática do USV WhiteBoat derivada da geometria do casco
=============================================================================
Substitui GM_T, GM_L, A_wp e I_wp digitados como constantes nos scripts de
simulação por valores calculados a partir da geometria do desenho técnico
(dois flutuadores cilíndricos paralelos) e da massa/posição do centro de
gravidade do veículo.

Fórmulas e proveniência: `docs/ACHADOS_AUDITORIA.md`, seção 3.

  - Volume deslocado:      V = m / rho
  - Calado de equilíbrio:  resolvido numericamente de V = 2·L·A_segmento(t),
    onde A_segmento(t) é a área do segmento circular submerso a profundidade
    t num flutuador de diâmetro `d` (fórmula padrão de segmento circular).
  - Boca na linha d'água:  b = 2·sqrt(r² - (r-t)²)  (corda do segmento em t)
  - A_wp = 2·L·b                                    (área do plano de flutuação)
  - I_wp = 2·(L·b³/12 + L·b·(s/2)²)                 (teorema dos eixos paralelos;
    `s` é a separação ENTRE CENTROS dos flutuadores, não o vão livre)
  - I_L  = 2·(b·L³/12)
  - BM_T = I_wp / V ;  BM_L = I_L / V
  - GM_T = KB + BM_T − KG ;  GM_L = KB + BM_L − KG

`KB` (posição do centro de empuxo acima da quilha) não é recalculado aqui —
vem de `[DISSERTAÇÃO]` (0,0841 m) e é um dado de geometria/carena estável,
não um parâmetro ajustado; é diferente de `KG`, que depende da configuração
de carga (varia com o hardware embarcado) e por isso é sempre um argumento
explícito, nunca um default.
"""

import numpy as np
from scipy.optimize import brentq

KB_DEFAULT = 0.0841  # m — [DISSERTAÇÃO], centro de empuxo acima da quilha


def _area_segmento(t, r):
    """Área do segmento circular submerso a profundidade t (0<=t<=2r), raio r."""
    if t <= 0:
        return 0.0
    if t >= 2 * r:
        return np.pi * r**2
    theta = 2 * np.arccos((r - t) / r)
    return 0.5 * r**2 * (theta - np.sin(theta))


def hidrostatica(m, rho, L, s, d, KG, KB=KB_DEFAULT):
    """Deriva a hidrostática de dois flutuadores cilíndricos paralelos.

    Parâmetros
    ----------
    m   : massa total do USV [kg]
    rho : massa específica da água [kg/m³]
    L   : comprimento do flutuador [m]
    s   : separação ENTRE CENTROS dos flutuadores [m] (não o vão livre)
    d   : diâmetro do flutuador [m]
    KG  : altura do centro de gravidade acima da quilha [m] (depende da carga)
    KB  : altura do centro de empuxo acima da quilha [m] (default: `[DISSERTAÇÃO]`)

    Retorna
    -------
    dict com: V, calado, b, A_wp, I_wp, I_L, BM_T, BM_L, GM_T, GM_L
    """
    r = d / 2.0
    V = m / rho

    def resid(t):
        return 2 * L * _area_segmento(t, r) - V

    if resid(1e-9) > 0 or resid(d - 1e-9) < 0:
        raise ValueError(
            f"Calado fora da faixa fisica [0, {d}] m para V={V:.6f} m^3 "
            f"(m={m}, rho={rho}, L={L}, d={d}) — geometria incompatível com a massa."
        )
    calado = brentq(resid, 1e-9, d - 1e-9)

    b = 2 * np.sqrt(r**2 - (r - calado) ** 2)
    A_wp = 2 * L * b
    I_wp = 2 * (L * b**3 / 12 + L * b * (s / 2) ** 2)
    I_L = 2 * (b * L**3 / 12)
    BM_T = I_wp / V
    BM_L = I_L / V
    GM_T = KB + BM_T - KG
    GM_L = KB + BM_L - KG

    return dict(V=V, calado=calado, b=b, A_wp=A_wp, I_wp=I_wp, I_L=I_L,
                BM_T=BM_T, BM_L=BM_L, GM_T=GM_T, GM_L=GM_L)


def _autoteste():
    """Reproduz os alvos de docs/ACHADOS_AUDITORIA.md seção 11, tolerância 0.5%."""
    r = hidrostatica(m=24.37838, rho=1025, L=1.27616, s=0.601, d=0.220, KG=0.1328)
    alvos = dict(calado=0.0646, b=0.2004, A_wp=0.5116, I_wp=0.04791,
                 GM_T=1.966, GM_L=2.870)
    print("── autoteste src/hydro.py (docs/ACHADOS_AUDITORIA.md seção 11) ──")
    falhou = False
    for k, alvo in alvos.items():
        val = r[k]
        erro_pct = abs(val - alvo) / abs(alvo) * 100
        status = "OK" if erro_pct <= 0.5 else "FALHOU"
        if status == "FALHOU":
            falhou = True
        print(f"  {k:8s} calculado={val:.5f}  alvo={alvo:.5f}  erro={erro_pct:.3f}%  [{status}]")
    if falhou:
        raise SystemExit(
            "AUTOTESTE FALHOU: src/hydro.py não reproduz docs/ACHADOS_AUDITORIA.md "
            "seção 11 dentro de 0.5%. PARE — não prosseguir até investigar."
        )
    print("  autoteste OK — todos os alvos dentro de 0.5%.")
    return r


if __name__ == "__main__":
    _autoteste()
