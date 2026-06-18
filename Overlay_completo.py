import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d
from pymavlink import mavutil

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.size': 11, 'axes.titlesize': 12,
    'axes.labelsize': 11, 'legend.fontsize': 9, 'figure.titlesize': 15,
    'axes.grid': True, 'grid.color': '#dee2e6', 'grid.linewidth': 0.8,
    'axes.spines.top': False, 'axes.spines.right': False,
})
COR_SIM = '#1864ab'   # simulação  (azul, tracejado)
COR_EXP = '#e8590c'   # experimento (laranja, sólido)
COR_EVT = '#c92a2a'   # instante da travessia

TRANSICOES = ['AR -> AGUA', 'AGUA -> AR']
# colunas: (rótulo, ylim)
COLUNAS = [('Aceleracao Vertical |Acc|-g  [m/s2]', (-40, 40)),
           ('Roll  [graus]', (-25, 25)),
           ('Pitch [graus]', (-25, 25))]
XLIM = (-6, 10)

COMUM = dict(g=9.8066, rho_w=997.0, z_T=0.15, kp_att=0.6, kd_att=0.25)
PAPER = dict(m=1.3884, V=1.5427e-3, Ixx=0.0142, Iyy=0.0142,
             Zw=0.77, Kp=0.002, Mq=0.002, Zq=0.08, Kpz=0.06,
             BG=0.02, Drot_ar=0.02, Drot_agua=0.3, D_ar=0.2, D_agua=25.0, **COMUM)
CAD = dict(m=10.24975, V=8.32862e-3, Ixx=0.34767, Iyy=0.41661,
           Zw=4.0, Kp=0.05, Mq=0.06, Zq=1.83, Kpz=1.45,
           BG=0.01, Drot_ar=0.05, Drot_agua=2.77, D_ar=0.5, D_agua=150.0, **COMUM)

# arquivos de log dos experimentos (Cenário 3)
LOGS = {'AR -> AGUA': 'log_37_UnknownDate.bin', 'AGUA -> AR': 'log_38_UnknownDate.bin'}
ALVOS = {'AR -> AGUA': (lambda t: 1.0 - 0.6 * t, 1.0),
         'AGUA -> AR': (lambda t: -3.0 + 0.6 * t, -3.0)}


def v_sub(z, p):
    if z >= p['z_T']:  return 0.0
    if z <= -p['z_T']: return p['V']
    return p['V'] * (p['z_T'] - z) / (2 * p['z_T'])

def frac(z, p):   return v_sub(z, p) / p['V']
def peso(p):      return p['m'] * p['g']
def empuxo(z, p): return p['rho_w'] * v_sub(z, p) * p['g']

def thrust(t, z, w, p, alvo):
    T = peso(p) + 8.0 * p['m'] * (alvo(t) - z) - 4.0 * p['m'] * w
    return float(np.clip(max(T, 0.0), 0.0, 4.0 * peso(p)))

def M_massa(z, p):
    f = frac(z, p)
    return np.array([[p['m'] + p['Zw'] * f, p['Kpz'] * f,         p['Zq'] * f],
                     [p['Kpz'] * f,          p['Ixx'] + p['Kp'] * f, 0.0],
                     [p['Zq'] * f,           0.0,                  p['Iyy'] + p['Mq'] * f]])

def simular(p, transicao, t_end=10.0, n=1200):
    alvo, z0 = ALVOS[transicao]
    def dyn(t, s):
        z, w, phi, pr, th, q = s
        F = thrust(t, z, w, p, alvo) - peso(p) + empuxo(z, p) \
            - ((1 - frac(z, p)) * p['D_ar'] + frac(z, p) * p['D_agua']) * w
        drot = (1 - frac(z, p)) * p['Drot_ar'] + frac(z, p) * p['Drot_agua']
        rest = lambda a: -p['rho_w'] * p['g'] * v_sub(z, p) * p['BG'] * np.sin(a)
        Mr = -p['kp_att'] * phi - p['kd_att'] * pr + rest(phi) - drot * pr
        Mp = -p['kp_att'] * th - p['kd_att'] * q + rest(th) - drot * q
        acc = np.linalg.solve(M_massa(z, p), np.array([F, Mr, Mp]))
        return [w, acc[0], pr, acc[1], q, acc[2]]
    sol = solve_ivp(dyn, [0, t_end], [z0, 0, 0, 0, 0, 0], method='DOP853',
                    dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    az = np.array([(thrust(ti, zi, wi, p, alvo) + empuxo(zi, p)
                    - ((1 - frac(zi, p)) * p['D_ar'] + frac(zi, p) * p['D_agua']) * wi) / p['m']
                   for ti, zi, wi in zip(t, z, w)])
    t_cross = t[np.argmin(np.abs(z))]
    return pd.DataFrame({'t': t - t_cross, 'acc': az - p['g'],
                         'roll': np.degrees(phi), 'pitch': np.degrees(th)})


def ler_log(caminho):
    """Lê .BIN ou .tlog via pymavlink. Aceita os nomes de mensagem de ambos
    os formatos (ATT/ATTITUDE, IMU/RAW_IMU, RCOU/SERVO_OUTPUT_RAW)."""
    mlog = mavutil.mavlink_connection(caminho)
    att, imu, rcou = [], [], []
    while True:
        msg = mlog.recv_match(blocking=False)
        if msg is None:
            break
        tp = msg.get_type()
        t = getattr(msg, 'TimeUS', None)
        t = (t / 1e6) if t is not None else getattr(msg, '_timestamp', 0.0)
        if t == 0:
            continue
        if tp == 'ATT':                                   # .BIN (graus)
            att.append((t, msg.Roll, msg.Pitch))
        elif tp == 'ATTITUDE':                            # .tlog (rad -> graus)
            att.append((t, np.degrees(msg.roll), np.degrees(msg.pitch)))
        elif tp == 'IMU' and getattr(msg, 'I', 0) == 0:   # .BIN (m/s2)
            imu.append((t, msg.AccX, msg.AccY, msg.AccZ))
        elif tp in ('RAW_IMU', 'SCALED_IMU'):             # .tlog (mg -> m/s2)
            imu.append((t, msg.xacc * 9.80665e-3, msg.yacc * 9.80665e-3, msg.zacc * 9.80665e-3))
        elif tp == 'RCOU':                                # .BIN
            rcou.append((t,) + tuple(getattr(msg, f'C{i}', np.nan) for i in range(1, 9)))
        elif tp == 'SERVO_OUTPUT_RAW':                    # .tlog
            rcou.append((t,) + tuple(getattr(msg, f'servo{i}_raw', np.nan) for i in range(1, 9)))
    att = pd.DataFrame(att, columns=['t', 'roll', 'pitch'])
    imu = pd.DataFrame(imu, columns=['t', 'ax', 'ay', 'az'])
    rcou = pd.DataFrame(rcou, columns=['t'] + [f'c{i}' for i in range(1, 9)])
    return att, imu, rcou

def detectar_transicao(imu, rcou):
    t = imu['t'].to_numpy()
    amag = np.sqrt(imu['ax']**2 + imu['ay']**2 + imu['az']**2).to_numpy()
    var = uniform_filter1d(amag**2, 40) - uniform_filter1d(amag, 40)**2  # só p/ detecção
    pwm = np.interp(t, rcou['t'].to_numpy(), rcou.iloc[:, 1:9].mean(axis=1).to_numpy())
    cand = [i for i in np.argsort(var)[::-1] if pwm[i] > 1200]
    return t[cand[0]]

def extrair_experimento(transicao, pre=6.0, pos=10.0):
    att, imu, rcou = ler_log(LOGS[transicao])
    t_tr = detectar_transicao(imu, rcou)
    a = att[(att['t'] >= t_tr - pre) & (att['t'] <= t_tr + pos)].copy()
    i = imu[(imu['t'] >= t_tr - pre) & (imu['t'] <= t_tr + pos)].copy()
    a['t'] = a['t'] - t_tr
    i['t'] = i['t'] - t_tr
    ref = a[(a['t'] >= -pre) & (a['t'] < -3)]                     # referência pré-travessia
    a['roll'] = a['roll'] - ref['roll'].mean()                    # Δ atitude (offset constante)
    a['pitch'] = a['pitch'] - ref['pitch'].mean()
    i['acc'] = np.sqrt(i['ax']**2 + i['ay']**2 + i['az']**2) - 9.81
    return a, i


def figura(nome_arquivo, titulo, sim=None, exp=None):
    """sim/exp = dict {transicao: dados} ; desenha o que estiver presente."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2))
    fig.suptitle(titulo, fontweight='bold')
    for r, tr in enumerate(TRANSICOES):
        for c, (rotulo, ylim) in enumerate(COLUNAS):
            ax = axes[r, c]
            chave = ['acc', 'roll', 'pitch'][c]
            if exp is not None and tr in exp:
                a, i = exp[tr]
                fonte = i if c == 0 else a
                ax.plot(fonte['t'], fonte[chave], color=COR_EXP, lw=1.4,
                        ls='-', label='Experimento (real)')
            if sim is not None and tr in sim:
                s = sim[tr]
                ax.plot(s['t'], s[chave], color=COR_SIM, lw=2.4,
                        ls='--', label='Simulacao (modelo)')
            ax.axvline(0, color=COR_EVT, ls=':', lw=1.4, label='Travessia (t=0)')
            ax.set_xlim(*XLIM); ax.set_ylim(*ylim)
            ax.set_xlabel('Tempo relativo a travessia [s]')
            if c == 0:
                ax.set_ylabel(tr, fontweight='bold')
            ax.set_title(rotulo, fontsize=10)
            if r == 0 and c == 2:
                h, l = ax.get_legend_handles_labels()
                ax.legend(h, l, loc='upper right', framealpha=0.9)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(nome_arquivo, bbox_inches='tight')
    plt.close(fig)

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    sim_paper = {tr: simular(PAPER, tr) for tr in TRANSICOES}
    sim_cad = {tr: simular(CAD, tr) for tr in TRANSICOES}
    exp = {tr: extrair_experimento(tr) for tr in TRANSICOES}

    # 1) Simulação drone 1 kg (modelo do artigo)
    figura('1_simulacao_1kg_paper.pdf',
           'CENARIO 1 - Simulacao Transicao de Meio  |  Drone 1 kg (modelo de Evald)',
           sim=sim_paper)

    # 2) Simulação drone 10 kg (modelo adaptado, Hydrone J v1)
    figura('2_simulacao_10kg_hydroneJ.pdf',
           'CENARIO 2 - Simulacao Transicao de Meio  |  Hydrone J v1 (10 kg, modelo adaptado)',
           sim=sim_cad)

    # 3) Experimento real (mesmo formato/proporção das simulações)
    figura('3_experimento_real_10kg.pdf',
           'CENARIO 3 - Experimento Real em Campo  |  Hydrone J v1 (10 kg)',
           exp=exp)

    # 4) Overlay Simulação 1 (1 kg) × Experimento
    figura('4_overlay_sim1kg_vs_experimento.pdf',
           'OVERLAY - Simulacao 1 kg (modelo Evald)  x  Experimento Real',
           sim=sim_paper, exp=exp)

    # 5) Overlay Simulação 2 (10 kg) × Experimento
    figura('5_overlay_sim10kg_vs_experimento.pdf',
           'OVERLAY - Simulacao 10 kg (Hydrone J v1)  x  Experimento Real',
           sim=sim_cad, exp=exp)

    print('Gerados: 1_simulacao_1kg_paper.pdf, 2_simulacao_10kg_hydroneJ.pdf, '
          '3_experimento_real_10kg.pdf, 4_overlay_sim1kg_vs_experimento.pdf, '
          '5_overlay_sim10kg_vs_experimento.pdf')


if __name__ == '__main__':
    main()