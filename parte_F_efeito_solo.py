"""
PARTE F — Efeito de solo diferencial (rotor-a-rotor), CORRIGIDO
===============================================================
CORREÇÃO DE SINAL (importante): numa análise anterior eu afirmei que o efeito
de solo diferencial DESESTABILIZA a atitude perto da superfície. Isso estava
ERRADO — era um sinal anti-restaurador imposto à mão, que fazia a integração
divergir (979°). Modelado rotor-a-rotor, sem impor sinal, o efeito é
ESTABILIZADOR: ao inclinar, o rotor mais baixo entra mais fundo no efeito de
solo, ganha empuxo e empurra aquele lado de volta para cima (auto-corretor).

Teste de sinal (veículo a +5° roll):
  z=0,30m -> M_roll=-0,42 N·m (restaura) ; z=0,12m -> -1,55 N·m (restaura, +forte)

CONSEQUÊNCIA: o efeito de solo NÃO é a fonte da instabilidade pré-travessia.
Testes adicionais mostram que nem o efeito de solo (estabiliza) nem o laço
controlador×ganho-GE×atraso (estável em parâmetros físicos) reproduzem a
oscilação experimental pré-cruzamento. A origem mais provável é
controle/aproximação + aerodinâmica não-estacionária (recirculação, superfície
livre sobre água) — fora da classe deste modelo rígido com GE quase-estático.

Este módulo adiciona o efeito de solo diferencial na forma CORRETA (limitada,
rotor-a-rotor) ao modelo acoplado da Parte E — uma melhoria de fidelidade
(maior estabilidade de atitude perto da superfície), NÃO um gerador de
instabilidade.

DEPS: pip install pymavlink numpy scipy matplotlib
Requer parte_A/B/D/E na pasta.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp

from parte_B_modelo_transmeio import thrust_cmd, peso, empuxo, arrasto_z, v_sub, frac_sub
from parte_D_reparametrizado import PARAMS_HYDRONE, _exp_att
from parte_A_sync_transicao import read_bin, detect_transicao
from parte_E_acoplamento import M_acoplada, _restaura, _drot, ROT

# ── geometria de rotores (config X) e perfil de efeito de solo ────
L_ARM = 0.30
A = L_ARM / np.sqrt(2)
ROTORES = [(A, A), (A, -A), (-A, A), (-A, -A)]   # (x, y) no corpo
GE = {'k_max': 2.0, 'h_ge': 0.15}                 # perfil suave, limitado


def kge_h(h):
    """Amplificação de empuxo por rotor em função da ALTURA REAL h do rotor
    acima da superfície. Suave e LIMITADA em [1, k_max]; sem singularidade em
    h->0 (ao contrário de Cheeseman–Bennett puro). h<=0 (rotor na água): 1."""
    if h <= 0:
        return 1.0
    return 1.0 + (GE['k_max'] - 1.0) / (1.0 + (h / GE['h_ge'])**2)


def momentos_ge(z_cg, phi, theta, T_total):
    """Momentos de roll/pitch do efeito de solo DIFERENCIAL, rotor-a-rotor.
    Naturalmente limitado (cada k_ge é limitado) e ESTABILIZADOR (o sinal sai
    da geometria, não é imposto). Só a parcela diferencial sobrevive; a uniforme
    cancela por simetria."""
    T0 = T_total / len(ROTORES)
    Mx = My = 0.0
    for (x, y) in ROTORES:
        h = z_cg + y * np.sin(phi) - x * np.sin(theta)   # altura inercial do rotor
        Fz = T0 * kge_h(h)
        Mx += y * Fz       # roll  = Σ y·Fz
        My += -x * Fz      # pitch = Σ -x·Fz
    return Mx, My


def dyn(t, s, p, alvo, ge_on=True):
    """Modelo acoplado (Parte E) + efeito de solo diferencial correto."""
    z, w, phi, pr, th, q = s
    T = thrust_cmd(t, z, w, p, alvo)
    F = T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)
    drot = _drot(z, p)
    mge_r, mge_p = momentos_ge(z, phi, th, T) if ge_on else (0.0, 0.0)
    Mr = -ROT['kp_att']*phi - ROT['kd_att']*pr + _restaura(z, phi, p) - drot*pr + mge_r
    Mp = -ROT['kp_att']*th  - ROT['kd_att']*q  + _restaura(z, th,  p) - drot*q  + mge_p
    acc = np.linalg.solve(M_acoplada(z, p), np.array([F, Mr, Mp]))
    return [w, acc[0], pr, acc[1], q, acc[2]]


def simular(p, alvo, s0, ge_on=True, t_end=20.0, n=2000):
    sol = solve_ivp(dyn, [0, t_end], s0, args=(p, alvo, ge_on), method='DOP853',
                    dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    return dict(t=t, z=z, phi=np.degrees(phi), theta=np.degrees(th),
                t_cross=t[np.argmin(np.abs(z))])


if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    p = PARAMS_HYDRONE

    # 1) confirmar: efeito de solo é LIMITADO e ESTABILIZADOR (não diverge)
    alvo = lambda t: 1.0 - 0.25*t                    # descida AR->ÁGUA
    s0 = [1.0, 0, np.radians(5), 0, np.radians(3), 0]  # inclinação inicial
    r_on = simular(p, alvo, s0, ge_on=True)
    r_off = simular(p, alvo, s0, ge_on=False)
    print("Efeito de solo diferencial (correto):")
    print(f"  roll pico COM GE  = {np.abs(r_on['phi']).max():.2f}°  (LIMITADO)")
    print(f"  roll pico SEM GE  = {np.abs(r_off['phi']).max():.2f}°")
    near = (r_on['z'] > 0) & (r_on['z'] < 0.6)
    print(f"  roll RMS perto da superfície:  COM={np.sqrt(np.mean(r_on['phi'][near]**2)):.2f}°  "
          f"SEM={np.sqrt(np.mean(r_off['phi'][near]**2)):.2f}°  -> GE {'estabiliza' if np.sqrt(np.mean(r_on['phi'][near]**2))<np.sqrt(np.mean(r_off['phi'][near]**2)) else 'piora'}")

    # 2) overlay vs experimento — mostrar que GE não cria a oscilação pré-travessia
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    fig.suptitle('Parte F — efeito de solo correto (estabilizador) vs experimento',
                 fontweight='bold')
    alvo_map = {'AR->ÁGUA': lambda t: 1.0-0.25*t, 'ÁGUA->AR': lambda t: -3.0+0.30*t}
    s0_map = {'AR->ÁGUA': [1.0,0,np.radians(2),0,np.radians(1),0],
              'ÁGUA->AR': [-3.0,0,np.radians(2),0,np.radians(1),0]}
    for ax, (binf, lbl) in zip(axes, [('log_37_UnknownDate.bin','AR->ÁGUA'),
                                       ('log_38_UnknownDate.bin','ÁGUA->AR')]):
        d = read_bin(binf); t_tr = detect_transicao(d)[0]['t_boot']
        te, re, pe = _exp_att(d, t_tr, pre=4.0, pos=8.0)
        s = simular(p, alvo_map[lbl], s0_map[lbl], ge_on=True)
        ts = s['t'] - s['t_cross']
        ax.plot(te, re, color='#d62728', lw=1.6, label='Roll exp')
        ax.plot(ts, s['phi'], color='#1971c2', lw=1.8, label='Roll sim (acopl.+GE)')
        ax.axvline(0, color='k', ls=':', alpha=.5); ax.set_xlim(-4, 8)
        ax.set_title(lbl); ax.set_xlabel('t − t_transição [s]'); ax.set_ylabel('Roll Δ [°]')
        ax.legend(fontsize=9); ax.grid(alpha=.3)
    plt.tight_layout(rect=[0,0,1,0.95]); plt.savefig('parte_F_ge.png', dpi=110); plt.close()
    print("\nSalvo: parte_F_ge.png")
