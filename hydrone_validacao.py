"""
hydrone_validacao.py — VALIDAÇÃO TRANS-MEIO DO HYDRONE (arquivo único)
======================================================================
UM modelo, DUAS versões de parâmetros. Roda os dois ensaios (ar->água e
água->ar) e produz a comparação sim x experimento para cada versão:

    VERSAO = 'paper'  -> modelo de Evald original (m=1,3884 kg)   [validação estrutural]
    VERSAO = 'cad'    -> Hydrone reparametrizado pelo CAD (m=10,25 kg) + coef. identificados

As partes A–F foram a investigação que levou a este modelo (detecção/sincronização,
núcleo trans-meio, acoplamento de massa adicionada, reparametrização, identificação).
Aqui está consolidado: o que muda entre "antigo" e "novo" é só o dicionário de
parâmetros — não o algoritmo.

O modelo é o mesmo 6-DOF (reduzido a heave+roll+pitch, onde mora a física da
travessia) com: peso, empuxo via V_sub(z), arrasto interpolado ar/água, e a
matriz de massa ACOPLADA (massa adicionada fora da diagonal heave<->atitude),
que é o mecanismo pelo qual a travessia perturba a atitude.

Mensurabilidade (ver discussão): valida-se heave (por proxy de força específica),
roll e pitch. Yaw é controlador-dominado; surge/sway não são observáveis sem GPS.

USO:   python3 hydrone_validacao.py          (gera as figuras das duas versões)
DEPS:  pip install pymavlink numpy scipy matplotlib
Coloque os .bin na mesma pasta deste script.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d

# ══════════════════════════════════════════════════════════════════
# CONFIGURAÇÃO
# ══════════════════════════════════════════════════════════════════
VERSOES = ['paper', 'cad']           # quais versões rodar/comparar
ENSAIOS = [
    {'bin': 'log_37_UnknownDate.bin', 'lbl': 'AR->ÁGUA',
     'alvo': lambda t: 1.0 - 0.25*t,  's0_z': 1.0},
    {'bin': 'log_38_UnknownDate.bin', 'lbl': 'ÁGUA->AR',
     'alvo': lambda t: -3.0 + 0.30*t, 's0_z': -3.0},
]

# ── PARÂMETROS: as duas versões, mesma estrutura ──────────────────
PARAMS = {
    'paper': {   # Evald et al., Tabela 2 (modelo original, sem reparametrizar)
        'm': 1.3884, 'V': 1.5427e-3, 'Ixx': 0.0142, 'Iyy': 0.0142, 'Izz': 0.0284,
        # acoplamento/arrasto em escala física do V do paper (pequenos)
        'Zw': 0.77, 'Kp': 0.002, 'Mq': 0.002, 'Zq': 0.08, 'Kpz': 0.06,
        'BG': 0.02, 'Drot_ar': 0.02, 'Drot_agua': 0.3, 'D_ar': 0.2, 'D_agua': 25.0,
    },
    'cad': {     # Hydrone real (CAD) + coeficientes identificados (Parte E)
        'm': 10.24975, 'V': 8.32862e-3, 'Ixx': 0.34767, 'Iyy': 0.41661, 'Izz': 0.38190,
        'Zw': 4.0, 'Kp': 0.05, 'Mq': 0.06, 'Zq': 1.83, 'Kpz': 1.45,
        'BG': 0.01, 'Drot_ar': 0.05, 'Drot_agua': 2.77, 'D_ar': 0.5, 'D_agua': 150.0,
    },
}
# constantes comuns
COMUM = {'g': 9.8066, 'rho_w': 997.0, 'r_prop': 0.12, 'z_T': 0.15, 'k_ge_max': 2.0,
         'm_payload': 0.0, 'kp_att': 0.6, 'kd_att': 0.25, 'kp_z': None, 'kd_z': None}

# instrumentação: a transição não é medida (baro interno, SURF=0) -> detectada
DET = {'var_win': 40, 'rcou_gate': 1200}    # detector inercial gated por motor


# ══════════════════════════════════════════════════════════════════
# MODELO (único para as duas versões)
# ══════════════════════════════════════════════════════════════════
def P(v):
    """Funde os parâmetros da versão 'v' com as constantes comuns."""
    return {**COMUM, **PARAMS[v]}

def v_sub(z, p):
    zT, V = p['z_T'], p['V']
    if z >= zT:  return 0.0
    if z <= -zT: return V
    return V * (zT - z) / (2*zT)

def frac_sub(z, p): return v_sub(z, p) / p['V']
def peso(p):        return p['m'] * p['g']
def empuxo(z, p):   return p['rho_w'] * v_sub(z, p) * p['g']

def arrasto_z(z, w, p):
    f = frac_sub(z, p)
    return -((1-f)*p['D_ar'] + f*p['D_agua']) * w

def efeito_solo(T, z, p):
    if z <= 0 or z > 5*p['r_prop']: return T
    r = p['r_prop']/(4*z)
    return T * (min(1/(1-r**2), p['k_ge_max']) if r < 1 else p['k_ge_max'])

def thrust_cmd(t, z, w, p, alvo):
    kp, kd = 8.0*p['m'], 4.0*p['m']
    T = peso(p) + kp*(alvo(t)-z) - kd*w
    return float(np.clip(efeito_solo(max(T, 0.0), z, p), 0.0, 4.0*peso(p)))

def M_massa(z, p):
    """Matriz de massa 3x3 [w, p_roll, q_pitch] com massa adicionada interpolada
    por submersão e ACOPLAMENTO heave<->roll/pitch fora da diagonal."""
    f = frac_sub(z, p)
    return np.array([
        [p['m'] + p['Zw']*f, p['Kpz']*f,        p['Zq']*f         ],
        [p['Kpz']*f,         p['Ixx'] + p['Kp']*f, 0.0             ],
        [p['Zq']*f,          0.0,               p['Iyy'] + p['Mq']*f],
    ])

def dyn(t, s, p, alvo):
    z, w, phi, pr, th, q = s
    T = thrust_cmd(t, z, w, p, alvo)
    F = T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)
    drot = (1-frac_sub(z, p))*p['Drot_ar'] + frac_sub(z, p)*p['Drot_agua']
    rest = lambda ang: -p['rho_w']*p['g']*v_sub(z, p)*p['BG']*np.sin(ang)
    Mr = -p['kp_att']*phi - p['kd_att']*pr + rest(phi) - drot*pr
    Mp = -p['kp_att']*th  - p['kd_att']*q  + rest(th)  - drot*q
    acc = np.linalg.solve(M_massa(z, p), np.array([F, Mr, Mp]))
    return [w, acc[0], pr, acc[1], q, acc[2]]

def simular(p, alvo, z0, t_end=18.0, n=1800):
    sol = solve_ivp(dyn, [0, t_end], [z0, 0, 0, 0, 0, 0], args=(p, alvo),
                    method='DOP853', dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    az = np.array([(thrust_cmd(ti, zi, wi, p, alvo)+empuxo(zi, p)+arrasto_z(zi, wi, p))/p['m']
                   for ti, zi, wi in zip(t, z, w)])
    return dict(t=t, z=z, phi=np.degrees(phi), theta=np.degrees(th), az=az,
                t_cross=t[np.argmin(np.abs(z))])


# ══════════════════════════════════════════════════════════════════
# EXPERIMENTO (leitura, detecção da transição, janela)
# ══════════════════════════════════════════════════════════════════
def read_bin(path):
    from pymavlink import mavutil
    m = mavutil.mavlink_connection(path)
    att, acc, rcou = [], [], []
    while True:
        msg = m.recv_match(type=['ATT', 'IMU', 'RCOU'], blocking=False)
        if msg is None: break
        t = msg.TimeUS/1e6; tp = msg.get_type()
        if tp == 'ATT': att.append([t, msg.Roll, msg.Pitch, msg.Yaw])
        elif tp == 'IMU' and getattr(msg, 'I', 0) == 0: acc.append([t, msg.AccX, msg.AccY, msg.AccZ])
        elif tp == 'RCOU': rcou.append([t] + [getattr(msg, f'C{i}', np.nan) for i in range(1, 9)])
    return {k: np.array(v) for k, v in [('att', att), ('acc', acc), ('rcou', rcou)]}

def detect_transicao(d):
    """Instante da travessia pelo pico de variância de |Acc| gated por motor."""
    acc, rcou = d['acc'], d['rcou']
    t = acc[:, 0]; amag = np.linalg.norm(acc[:, 1:4], axis=1)
    var = uniform_filter1d(amag**2, DET['var_win']) - uniform_filter1d(amag, DET['var_win'])**2
    pwm = np.interp(t, rcou[:, 0], np.nanmean(rcou[:, 1:], axis=1))
    cand = [i for i in np.argsort(var)[::-1] if pwm[i] > DET['rcou_gate']]
    return t[cand[0]]

def exp_janela(d, t_tr, pre=6.0, pos=10.0):
    att, acc = d['att'], d['acc']
    ma = (att[:, 0] >= t_tr-pre) & (att[:, 0] <= t_tr+pos)
    mc = (acc[:, 0] >= t_tr-pre) & (acc[:, 0] <= t_tr+pos)
    ref = lambda t, y: y - y[(t >= -pre) & (t < -1)].mean()
    ta = att[ma, 0]-t_tr; tc = acc[mc, 0]-t_tr
    return dict(t_att=ta, roll=ref(ta, att[ma, 1]), pitch=ref(ta, att[ma, 2]),
                t_acc=tc, amag=ref(tc, np.linalg.norm(acc[mc, 1:4], axis=1)))


# ══════════════════════════════════════════════════════════════════
# FIGURA: uma versão, os dois ensaios, 3 DOF (força/roll/pitch)
# ══════════════════════════════════════════════════════════════════
def figura(versao):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    p = P(versao)
    titulo = {'paper': 'MODELO ANTIGO (paper, 1,39 kg)', 'cad': 'MODELO NOVO (CAD, 10,25 kg + acoplamento)'}[versao]
    fig, axes = plt.subplots(2, 3, figsize=(17, 9))
    fig.suptitle(f'{titulo}  ×  experimento   (t=0: travessia)', fontsize=14, fontweight='bold')
    for row, e in enumerate(ENSAIOS):
        d = read_bin(e['bin']); t_tr = detect_transicao(d); ex = exp_janela(d, t_tr)
        sim = simular(p, e['alvo'], e['s0_z']); ts = sim['t'] - sim['t_cross']
        # col 0: força específica vertical | col 1: roll | col 2: pitch
        axes[row, 0].plot(ex['t_acc'], ex['amag'], '#d62728', lw=0.6, alpha=.4)
        axes[row, 0].plot(ex['t_acc'], uniform_filter1d(ex['amag'], 20), '#d62728', lw=1.5, label='exp')
        axes[row, 0].plot(ts, sim['az']-sim['az'][ts < -1].mean() if (ts < -1).any() else sim['az'],
                          '#1971c2', lw=1.8, label='sim')
        axes[row, 0].set_ylabel(f"{e['lbl']}\nΔ força esp. [m/s²]"); axes[row, 0].set_ylim(-6, 6)
        for col, simkey, expkey, lab in [(1, 'phi', 'roll', 'Roll'), (2, 'theta', 'pitch', 'Pitch')]:
            axes[row, col].plot(ex['t_att'], ex[expkey], '#d62728', lw=1.5, label='exp')
            axes[row, col].plot(ts, sim[simkey], '#1971c2', lw=1.8, label='sim')
            axes[row, col].set_ylabel(f'Δ {lab} [°]')
        for col in range(3):
            axes[row, col].axvline(0, color='k', ls=':', alpha=.5)
            axes[row, col].set_xlim(-6, 10); axes[row, col].grid(alpha=.3)
            axes[row, col].legend(fontsize=8); axes[row, col].set_xlabel('t − t_transição [s]')
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fn = f'validacao_{versao}.png'
    plt.savefig(fn, dpi=110); plt.close()
    print(f"  -> {fn}")
    # regime de flutuabilidade (resultado quantitativo)
    print(f"     Fb/W = {p['rho_w']*p['V']/p['m']:.3f}  "
          f"({'flutua' if p['rho_w']*p['V']/p['m'] > 1 else 'afunda'})")


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for v in VERSOES:
        print(f"\n=== VERSÃO: {v} ===")
        figura(v)
    print("\nConcluído.")
