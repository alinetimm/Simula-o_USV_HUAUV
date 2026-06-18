"""
PARTE C — Canal rotacional + Overlay estrutural sim x experimento
==================================================================
Fecha o ciclo: estende o núcleo da Parte B com roll/pitch (o transiente de
atitude que os logs mais mostram na travessia) e sobrepõe a simulação aos
dados experimentais já SINCRONIZADOS pela Parte A.

Modelo rotacional (estrutural, não fiel em magnitude):
  - voo de atitude estabilizado por PD (no ar a atitude fica ~0, como num
    quadrirrotor controlado);
  - restauração metacêntrica ATIVA POR SUBMERSÃO (∝ V_sub), análoga ao GM do
    casco — só age quando há volume submerso;
  - arrasto rotacional interpolado ar<->água;
  - inércia adicionada na água;
  - TORQUE DE IMPACTO na interface: pulso ∝ velocidade de cruzamento e
    centrado em z=0 (a assimetria do splash). É o mecanismo que injeta o
    transiente — em vez de aparecer "do nada", ele escala com a brusquidão da
    travessia, o que é o comportamento estrutural a validar.

MÉTRICA: estrutural (protocolo, Sargent). Verifica-se se o FENÔMENO ocorre,
na DIREÇÃO certa e no INSTANTE relativo certo — sem exigir casamento numérico
(o modelo roda a 1,39 kg; o protótipo tem ~10 kg).

DEPS: pip install pymavlink numpy scipy matplotlib
Requer parte_A_sync_transicao.py e parte_B_modelo_transmeio.py na mesma pasta.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d

from parte_B_modelo_transmeio import (
    PARAMS_PAPER, PARAMS_PROTO, v_sub, frac_sub, empuxo, peso,
    arrasto_z, massa_adic_z, efeito_solo, thrust_cmd,
)
from parte_A_sync_transicao import read_bin, detect_transicao

# parâmetros rotacionais acrescidos (estruturais)
ROT = {
    'Ixx': 0.0142, 'Iyy': 0.0142,
    'GM': 0.05,                 # altura metacêntrica equivalente [m] (submerso)
    'Drot_ar': 0.05, 'Drot_agua': 2.5,   # arrasto rotacional [N·m·s/rad]
    'Iadd_agua': 0.01,          # inércia adicionada na água [kg·m²]
    'kp_att': 0.6, 'kd_att': 0.25,       # PD de atitude (level-hold)
    'A_impact': 0.9,            # ganho do torque de impacto na interface
}


def torque_impacto(z, w, p, eixo):
    """Pulso de torque na interface: ∝ velocidade de cruzamento |w|, centrado
    em z=0 (largura z_T), com leve assimetria roll/pitch. Modela o momento de
    splash/impacto que perturba a atitude na travessia."""
    env = np.exp(-(z / p['z_T'])**2)
    asym = 1.0 if eixo == 'roll' else -0.7
    return ROT['A_impact'] * asym * w * env


def restauracao_rot(z, ang, p):
    """Momento restaurador metacêntrico, ativo ∝ submersão: M = -rho_w g V_sub GM sin(ang)."""
    return -p['rho_w'] * p['g'] * v_sub(z, p) * ROT['GM'] * np.sin(ang)


def _drot(z, p):
    f = frac_sub(z, p)
    return (1 - f) * ROT['Drot_ar'] + f * ROT['Drot_agua']


def dyn_transmeio(t, s, p, alvo):
    """Estado s = [z, w, phi, p_roll, theta, q_pitch]. Heave (Parte B) + roll +
    pitch acoplados ao meio via V_sub."""
    z, w, phi, pr, th, q = s
    # heave (igual à Parte B)
    T = thrust_cmd(t, z, w, p, alvo)
    F_net = T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)
    w_dot = F_net / (p['m'] + massa_adic_z(z, p))
    # rotacional
    Iadd = frac_sub(z, p) * ROT['Iadd_agua']
    drot = _drot(z, p)
    tau_roll = (-ROT['kp_att']*phi - ROT['kd_att']*pr
                + restauracao_rot(z, phi, p) - drot*pr + torque_impacto(z, w, p, 'roll'))
    tau_pitch = (-ROT['kp_att']*th - ROT['kd_att']*q
                 + restauracao_rot(z, th, p) - drot*q + torque_impacto(z, w, p, 'pitch'))
    p_dot = tau_roll / (ROT['Ixx'] + Iadd)
    q_dot = tau_pitch / (ROT['Iyy'] + Iadd)
    return [w, w_dot, pr, p_dot, q, q_dot]


def specific_force_z(t, z, w, p, alvo):
    T = thrust_cmd(t, z, w, p, alvo)
    return (T + empuxo(z, p) + arrasto_z(z, w, p)) / p['m']


def simular(p, alvo, s0, t_end=20.0, n=2000):
    sol = solve_ivp(dyn_transmeio, [0, t_end], s0, args=(p, alvo),
                    method='DOP853', dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    az = np.array([specific_force_z(ti, zi, wi, p, alvo) for ti, zi, wi in zip(t, z, w)])
    # instante de cruzamento da superfície na sim (z=0)
    cross = t[np.argmin(np.abs(z))]
    return dict(t=t, z=z, w=w, phi=np.degrees(phi), theta=np.degrees(th),
                az=az, t_cross=cross)


# ──────────────────────────────────────────────────────────────────
# EXPERIMENTO: sinais ao redor da transição (sincronizados pela Parte A)
# ──────────────────────────────────────────────────────────────────
def exp_window(d, t_tr, pre=6.0, pos=10.0):
    """Extrai IMU |Acc| e atitude numa janela em torno do instante de transição
    t_tr (tempo de boot, da Parte A), com o tempo recentrado em t_tr."""
    acc, att = d['acc'], d['att']
    amag = np.sqrt(acc[:, 1]**2 + acc[:, 2]**2 + acc[:, 3]**2)
    ma = (acc[:, 0] >= t_tr - pre) & (acc[:, 0] <= t_tr + pos)
    mt = (att[:, 0] >= t_tr - pre) & (att[:, 0] <= t_tr + pos)
    return dict(t_acc=acc[ma, 0]-t_tr, amag=amag[ma],
                t_att=att[mt, 0]-t_tr, roll=att[mt, 1], pitch=att[mt, 2])


def detrend(t, y, ref=(-6, -1)):
    """Remove a média da janela de referência (pré-transição)."""
    m = (t >= ref[0]) & (t < ref[1])
    return y - (y[m].mean() if m.any() else 0.0)


# ──────────────────────────────────────────────────────────────────
# OVERLAY ESTRUTURAL
# ──────────────────────────────────────────────────────────────────
def overlay(binf, t_tr, lbl, alvo, s0, pre=6.0, pos=10.0):
    import matplotlib
    matplotlib.use('Agg'); import matplotlib.pyplot as plt
    d = read_bin(binf)
    ex = exp_window(d, t_tr, pre, pos)

    # sim: alinhar cruzamento -> 0 (mesmo zero do experimento recentrado em t_tr)
    r = simular(PARAMS_PAPER, alvo, s0)
    rp = simular(PARAMS_PROTO, alvo, s0)
    ts = r['t'] - r['t_cross']
    tsp = rp['t'] - rp['t_cross']

    fig, ax = plt.subplots(1, 2, figsize=(15, 5.5))
    fig.suptitle(f'Overlay ESTRUTURAL — {lbl}   (t=0: travessia da interface)',
                 fontweight='bold')
    # painel 1: força específica vertical (deviação do baseline)
    ax[0].plot(ex['t_acc'], detrend(ex['t_acc'], ex['amag']),
               color='#d62728', lw=0.7, alpha=.5, label='|Acc| exp (bruto)')
    ax[0].plot(ex['t_acc'], detrend(ex['t_acc'], uniform_filter1d(ex['amag'], 20)),
               color='#d62728', lw=1.6, label='|Acc| exp (média)')
    ax[0].plot(ts, detrend(ts, r['az']), color='#1971c2', lw=1.8, label='sim paper')
    ax[0].plot(tsp, detrend(tsp, rp['az']), color='#e8590c', lw=1.4, ls='--', label='sim proto')
    ax[0].axvline(0, color='k', ls=':', alpha=.5)
    ax[0].set_xlim(-pre, pos); ax[0].set_ylim(-6, 6)
    ax[0].set_title('Força específica vertical Δ [m/s²]'); ax[0].set_xlabel('t − t_transição [s]')
    ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
    # painel 2: atitude (deviação do baseline)
    ax[1].plot(ex['t_att'], detrend(ex['t_att'], ex['roll']), color='#d62728', lw=1.4, label='Roll exp')
    ax[1].plot(ex['t_att'], detrend(ex['t_att'], ex['pitch']), color='#c92a2a', lw=1.0, ls=':', label='Pitch exp')
    ax[1].plot(ts, detrend(ts, r['phi']), color='#1971c2', lw=1.8, label='Roll sim paper')
    ax[1].plot(ts, detrend(ts, r['theta']), color='#1864ab', lw=1.0, ls=':', label='Pitch sim paper')
    ax[1].axvline(0, color='k', ls=':', alpha=.5)
    ax[1].set_xlim(-pre, pos)
    ax[1].set_title('Atitude Δ [graus]'); ax[1].set_xlabel('t − t_transição [s]')
    ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fn = f'overlay_estrutural_{lbl.replace("->","_").replace(" ","")}.png'
    plt.savefig(fn, dpi=110); plt.close()

    # checklist estrutural
    def transiente(t, y, w0=0.0, w1=3.0):
        m = (t >= w0) & (t <= w1); return np.ptp(y[m]) if m.any() else 0.0
    print(f"\n── CHECKLIST ESTRUTURAL — {lbl} ──")
    print(f"  Transiente |Acc| pós-travessia:  exp={transiente(ex['t_acc'],ex['amag']):.2f} m/s²  "
          f"sim_paper={transiente(ts,r['az']):.2f}  sim_proto={transiente(tsp,rp['az']):.2f}")
    print(f"  Transiente Roll pós-travessia:   exp={transiente(ex['t_att'],ex['roll']):.2f}°  "
          f"sim_paper={transiente(ts,r['phi']):.2f}°")
    return fn


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    def alvo_descida(t): return 1.0 - 0.25 * t
    def alvo_subida(t):  return -3.0 + 0.30 * t

    ensaios = [
        ('log_37_UnknownDate.bin', 'AR->ÁGUA', alvo_descida, [1.0, 0, 0, 0, 0, 0]),
        ('log_38_UnknownDate.bin', 'ÁGUA->AR', alvo_subida, [-3.0, 0, 0, 0, 0, 0]),
    ]
    for binf, lbl, alvo, s0 in ensaios:
        d = read_bin(binf)
        cand = detect_transicao(d)
        t_tr = cand[0]['t_boot']        # instante detectado (Parte A)
        print(f"\n===== {lbl} =====  transição detectada t_boot={t_tr:.1f}s")
        fn = overlay(binf, t_tr, lbl, alvo, s0)
        print(f"  -> {fn}")
