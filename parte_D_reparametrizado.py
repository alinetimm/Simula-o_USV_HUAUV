"""
PARTE D — Modelo do Hydrone reparametrizado (CAD) + identificação
==================================================================
Substitui os parâmetros do paper pelos valores REAIS do Hydrone atual,
extraídos do CAD (SolidWorks, montagem_novosuporte_X650), e IDENTIFICA os
coeficientes que não se medem no CAD (arrasto rotacional ar/água, restauração
metacêntrica, inércia adicionada, ganho de impacto) ajustando o modelo ao
transiente de atitude experimental — o único canal que os logs sustentam.

CAD (lido de Propriedades de massa):
  m   = 10249,75 g            -> 10,2498 kg
  V   = 8 328 619,13 mm³      -> 8,3286e-3 m³   (8,33 L)
  Ixx = 347 671 892,10 g·mm²  -> 0,34767 kg·m²  (no CoM)
  Iyy = 416 608 000,77 g·mm²  -> 0,41661 kg·m²
  Izz = 381 903 185,13 g·mm²  -> 0,38190 kg·m²
  CoM = (-154,92, -132,55, -19,55) mm

CORREÇÃO DE REGIME: com o V real, Fb/W = 0,81 (afunda SUAVEMENTE, ~19 N
líquidos), e não 0,15 como dava com o V do paper. O modelo agora prevê o
regime correto do protótipo.

LIMITE HONESTO: a identificação roda só sobre a ATITUDE. Sem profundidade
medida nos logs, o canal vertical continua não-validável; arrasto/massa
adicionada de heave ficam em valores físicos plausíveis, NÃO identificados.

DEPS: pip install pymavlink numpy scipy matplotlib
Requer parte_A_sync_transicao.py e parte_B_modelo_transmeio.py na pasta.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares
from scipy.ndimage import uniform_filter1d

from parte_B_modelo_transmeio import (
    v_sub, frac_sub, empuxo, peso, arrasto_z, massa_adic_z, efeito_solo, thrust_cmd,
)
from parte_A_sync_transicao import read_bin, detect_transicao

# ──────────────────────────────────────────────────────────────────
# PARÂMETROS REAIS DO HYDRONE (CAD)
# ──────────────────────────────────────────────────────────────────
PARAMS_HYDRONE = {
    'nome': 'hydrone_cad',
    'm':      10.24975,        # kg   (balança/CAD)
    'V':      8.32862e-3,      # m³   (CAD — ver ressalva de volume de deslocamento)
    'g':      9.8066,
    'rho_w':  997.0,
    'rho_a':  1.293,
    'r_prop': 0.12,
    'z_T':    0.15,            # meia-altura da zona de transição (~casulo do CAD)
    # heave (NÃO identificável: sem profundidade medida — valores físicos)
    'D_ar':   0.5,
    'D_agua': 150.0,
    'ma_agua': 4.0,           # ~0,5·rho_w·V (massa adicionada de bluff body)
    'k_ge_max': 2.0,
    # inércias do CAD (kg·m²)
    'Ixx': 0.34767, 'Iyy': 0.41661, 'Izz': 0.38190,
}

# chute inicial dos coeficientes rotacionais a identificar
ROT0 = {'GM': 0.05, 'Drot_ar': 0.05, 'Drot_agua': 2.5, 'Iadd_agua': 0.02, 'A_impact': 0.9}
# limites de busca (físicos)
ROT_BOUNDS = {
    'GM':        (0.005, 0.40),
    'Drot_ar':   (0.0,   1.0),
    'Drot_agua': (0.2,   20.0),
    'Iadd_agua': (0.0,   0.3),
    'A_impact':  (0.0,   8.0),
}
ROT_KEYS = ['GM', 'Drot_ar', 'Drot_agua', 'Iadd_agua', 'A_impact']


# ──────────────────────────────────────────────────────────────────
# DINÂMICA (heave Parte B + rotacional parametrizado por 'rot')
# ──────────────────────────────────────────────────────────────────
def _drot(z, p, rot):
    f = frac_sub(z, p)
    return (1 - f) * rot['Drot_ar'] + f * rot['Drot_agua']

def _torque_impacto(z, w, p, rot, eixo):
    env = np.exp(-(z / p['z_T'])**2)
    asym = 1.0 if eixo == 'roll' else -0.7
    return rot['A_impact'] * asym * w * env

def _restaura(z, ang, p, rot):
    return -p['rho_w'] * p['g'] * v_sub(z, p) * rot['GM'] * np.sin(ang)

def dyn(t, s, p, rot, alvo, kp_att=0.6, kd_att=0.25):
    z, w, phi, pr, th, q = s
    T = thrust_cmd(t, z, w, p, alvo)
    w_dot = (T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)) / (p['m'] + massa_adic_z(z, p))
    Iadd = frac_sub(z, p) * rot['Iadd_agua']
    drot = _drot(z, p, rot)
    tau_r = -kp_att*phi - kd_att*pr + _restaura(z, phi, p, rot) - drot*pr + _torque_impacto(z, w, p, rot, 'roll')
    tau_p = -kp_att*th  - kd_att*q  + _restaura(z, th,  p, rot) - drot*q  + _torque_impacto(z, w, p, rot, 'pitch')
    return [w, w_dot, pr, tau_r/(p['Ixx']+Iadd), q, tau_p/(p['Iyy']+Iadd)]

def simular(p, rot, alvo, s0, t_end=20.0, n=2000):
    sol = solve_ivp(dyn, [0, t_end], s0, args=(p, rot, alvo), method='DOP853',
                    dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    t_cross = t[np.argmin(np.abs(z))]
    return dict(t=t, z=z, phi=np.degrees(phi), theta=np.degrees(th), t_cross=t_cross)


# ──────────────────────────────────────────────────────────────────
# IDENTIFICAÇÃO: ajusta 'rot' ao transiente de atitude experimental
# ──────────────────────────────────────────────────────────────────
def _exp_att(d, t_tr, pre=4.0, pos=8.0):
    att = d['att']
    m = (att[:, 0] >= t_tr-pre) & (att[:, 0] <= t_tr+pos)
    t = att[m, 0]-t_tr
    roll = att[m, 1]; pitch = att[m, 2]
    ref = (t >= -pre) & (t < -1)
    return t, roll-roll[ref].mean(), pitch-pitch[ref].mean()

def identificar(ensaios, alvo_map, s0_map, pre=4.0, pos=8.0):
    """Ajusta os 5 coeficientes rotacionais minimizando o resíduo entre roll
    simulado e roll medido, SOMADO sobre os dois ensaios (ar->água e água->ar).
    Fita só o roll (canal mais limpo). Retorna rot identificado + diagnóstico."""
    exps = []
    for binf, t_tr, lbl in ensaios:
        d = read_bin(binf)
        te, re, pe = _exp_att(d, t_tr, pre, pos)
        exps.append((lbl, te, re, alvo_map[lbl], s0_map[lbl]))

    def unpack(x):
        return {k: v for k, v in zip(ROT_KEYS, x)}

    def resid(x):
        rot = unpack(x)
        r = []
        for lbl, te, re, alvo, s0 in exps:
            sim = simular(PARAMS_HYDRONE, rot, alvo, s0)
            ts = sim['t'] - sim['t_cross']
            sr = np.interp(te, ts, sim['phi'])      # roll sim na grade do exp
            r.append(sr - re)
        return np.concatenate(r)

    x0 = np.array([ROT0[k] for k in ROT_KEYS])
    lo = np.array([ROT_BOUNDS[k][0] for k in ROT_KEYS])
    hi = np.array([ROT_BOUNDS[k][1] for k in ROT_KEYS])
    res = least_squares(resid, x0, bounds=(lo, hi), method='trf',
                        x_scale='jac', max_nfev=300)
    rot = unpack(res.x)
    rms0 = np.sqrt(np.mean(resid(x0)**2))
    rms1 = np.sqrt(np.mean(res.fun**2))
    return rot, dict(rms_inicial=rms0, rms_final=rms1, nfev=res.nfev, exps=exps)


# ──────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("REGIME DE FLUTUABILIDADE (CAD):")
    p = PARAMS_HYDRONE
    print(f"  Fb/W = {p['rho_w']*p['V']/p['m']:.3f}  (Fb={p['rho_w']*p['V']*p['g']:.1f} N, "
          f"W={p['m']*p['g']:.1f} N, net={(p['m']-p['rho_w']*p['V'])*p['g']:+.1f} N) -> afunda suave\n")

    def alvo_descida(t): return 1.0 - 0.25*t
    def alvo_subida(t):  return -3.0 + 0.30*t
    alvo_map = {'AR->ÁGUA': alvo_descida, 'ÁGUA->AR': alvo_subida}
    s0_map   = {'AR->ÁGUA': [1.0,0,0,0,0,0], 'ÁGUA->AR': [-3.0,0,0,0,0,0]}

    # instantes de transição (Parte A)
    ensaios = []
    for binf, lbl in [('log_37_UnknownDate.bin','AR->ÁGUA'), ('log_38_UnknownDate.bin','ÁGUA->AR')]:
        d = read_bin(binf); t_tr = detect_transicao(d)[0]['t_boot']
        ensaios.append((binf, t_tr, lbl))
        print(f"  {lbl}: transição t_boot={t_tr:.1f}s")

    print("\nIdentificando coeficientes rotacionais (ajuste ao roll experimental)...")
    rot, diag = identificar(ensaios, alvo_map, s0_map)
    print(f"  RMS roll: {diag['rms_inicial']:.2f}° -> {diag['rms_final']:.2f}°  ({diag['nfev']} aval.)")
    print("  Coeficientes identificados:")
    for k in ROT_KEYS:
        print(f"    {k:10s} = {rot[k]:.4f}")

    # overlay com parâmetros identificados
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    fig.suptitle('Hydrone CAD + coef. identificados — Roll sim x exp (t=0: travessia)',
                 fontweight='bold')
    for ax, (binf, t_tr, lbl) in zip(axes, ensaios):
        d = read_bin(binf); te, re, pe = _exp_att(d, t_tr)
        sim = simular(PARAMS_HYDRONE, rot, alvo_map[lbl], s0_map[lbl])
        ts = sim['t']-sim['t_cross']
        ax.plot(te, re, color='#d62728', lw=1.6, label='Roll exp')
        ax.plot(ts, sim['phi'], color='#1971c2', lw=1.8, label='Roll sim (CAD+ident)')
        ax.axvline(0, color='k', ls=':', alpha=.5); ax.set_xlim(-4, 8)
        ax.set_title(lbl); ax.set_xlabel('t − t_transição [s]'); ax.set_ylabel('Roll Δ [°]')
        ax.legend(fontsize=9); ax.grid(alpha=.3)
    plt.tight_layout(rect=[0,0,1,0.95]); plt.savefig('parte_D_identificacao.png', dpi=110); plt.close()
    print("\nSalvo: parte_D_identificacao.png")
