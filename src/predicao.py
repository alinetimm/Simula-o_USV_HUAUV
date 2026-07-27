"""
src/predicao.py — Predição direta de resposta ao pouso, a partir da hidrostática
===================================================================================
Dado `m_HUAUV` e a posição do pad de pouso (x, y), prevê o degrau estático de
roll e de pitch e o período natural de roll — sem nenhum parâmetro ajustado
ao log que essas previsões depois são comparadas contra.

Fórmulas: `docs/ACHADOS_AUDITORIA.md`, seção 5.

  - Degrau de roll:   sin(φ) = m_HUAUV·y / ((m_usv + m_HUAUV)·GM_T)
  - Degrau de pitch:  sin(θ) = m_HUAUV·x / ((m_usv + m_HUAUV)·GM_L)
  - Período de roll:  T = 2π·sqrt(I_xx·1.1 / (rho·g·V·GM_T))
    (o fator 1.1 é a massa adicionada em rotação, 10% de I_xx — mesma
    convenção já usada nos scripts, ver `MA[3,3]=0.1*Ixx`)
"""

import numpy as np

from hydro import hidrostatica


def degrau_roll(m_usv, m_HUAUV, y, GM_T):
    """Degrau estático de roll [graus] para um HUAUV de massa m_HUAUV pousado
    em offset lateral y [m] do plano de simetria."""
    return np.degrees(np.arcsin(m_HUAUV * y / ((m_usv + m_HUAUV) * GM_T)))


def degrau_pitch(m_usv, m_HUAUV, x, GM_L):
    """Degrau estático de pitch [graus] para offset longitudinal x [m]."""
    return np.degrees(np.arcsin(m_HUAUV * x / ((m_usv + m_HUAUV) * GM_L)))


def periodo_roll(I_xx, rho, g, V, GM_T, fator_massa_adicional=1.1):
    """Período natural de roll [s]."""
    return 2 * np.pi * np.sqrt(I_xx * fator_massa_adicional / (rho * g * V * GM_T))


def predizer(m_usv, I_xx, rho, g, V, GM_T, GM_L, m_HUAUV, x, y):
    """Empacota as três predições a partir de hidrostática já calculada
    (ver hydro.hidrostatica) e da posição do pad."""
    return dict(
        roll_deg=degrau_roll(m_usv, m_HUAUV, y, GM_T),
        pitch_deg=degrau_pitch(m_usv, m_HUAUV, x, GM_L),
        periodo_roll_s=periodo_roll(I_xx, rho, g, V, GM_T),
    )


def _autoteste():
    """Reproduz os alvos de docs/ACHADOS_AUDITORIA.md seção 11, tolerância 0.5%."""
    m_usv = 24.37838
    I_xx = 3.95093
    rho = 1025
    g = 9.81
    hid = hidrostatica(m=m_usv, rho=rho, L=1.27616, s=0.601, d=0.220, KG=0.1328)

    pred = predizer(m_usv=m_usv, I_xx=I_xx, rho=rho, g=g, V=hid["V"],
                    GM_T=hid["GM_T"], GM_L=hid["GM_L"],
                    m_HUAUV=10.0, x=0.319, y=0.250)

    alvos = dict(roll_deg=2.12, pitch_deg=1.85, periodo_roll_s=0.604)
    print("── autoteste src/predicao.py (docs/ACHADOS_AUDITORIA.md seção 11) ──")
    falhou = False
    for k, alvo in alvos.items():
        val = pred[k]
        erro_pct = abs(val - alvo) / abs(alvo) * 100
        status = "OK" if erro_pct <= 0.5 else "FALHOU"
        if status == "FALHOU":
            falhou = True
        print(f"  {k:16s} calculado={val:.4f}  alvo={alvo:.4f}  erro={erro_pct:.3f}%  [{status}]")
    if falhou:
        raise SystemExit(
            "AUTOTESTE FALHOU: src/predicao.py não reproduz docs/ACHADOS_AUDITORIA.md "
            "seção 11 dentro de 0.5%. PARE — não prosseguir até investigar."
        )
    print("  autoteste OK — todos os alvos dentro de 0.5%.")
    return pred


if __name__ == "__main__":
    _autoteste()
