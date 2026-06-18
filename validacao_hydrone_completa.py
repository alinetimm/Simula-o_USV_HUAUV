#!/usr/bin/env python3
"""
validacao_hydrone_completa.py  —  ALGORITMO ÚNICO DE VALIDAÇÃO TRANS-MEIO
=========================================================================
Consolida o arcabouço de "missão contínua" da equipe (aéreo -> submerso ->
emersão) com o modelo dinâmico do Hydrone, produzindo a COMPARAÇÃO
modelo × experimento de forma limpa e conceitualmente revisada.

REVISÕES CONCEITUAIS aplicadas sobre o script original da equipe:
  1. Eventos de travessia DETECTADOS (pico de variância de |Acc| com motores
     ativos), não digitados do vídeo  -> sincronização objetiva.
  2. Barômetros (I=0, o externo que varia) RE-ZERADOS nas emendas -> remove os
     saltos de referência entre logs (cada log boota com seu próprio zero).
  3. Barômetro rotulado NÃO-CALIBRADO em água: submerso ele vê ~cm de coluna
     d'água lidos pela fórmula do ar; a escala em metros é qualitativa.
  4. Domínio de validade do modelo explícito: TRANSIÇÕES (estrutural) +
     SUBMERSO (quantitativo). Fora disso o modelo não tem entrada de
     perturbação e não é plotado (uma reta em zero enganaria).
  5. Mecanismo físico correto: acoplamento de massa adicionada heave<->atitude
     (não torque de impacto ad-hoc). Efeito de solo diferencial é estabilizador
     (não desestabilizador) e foi deixado fora por não ser a fonte da dinâmica.

REGRAS RESPEITADAS:
  - dados reais dos logs nunca são alterados (só deslocados no tempo p/ alinhar
    e re-zerados em offset de referência — nenhuma amostra é modificada);
  - nada fisicamente incorreto: a sobreposição de amplitude da travessia, que a
    instrumentação não sustenta, NÃO é forçada; mostra-se o que é honesto
    (estrutural na travessia, quantitativo no submerso);
  - saídas em PDF (vetorial) para artigo.

Saídas:  fig1_missao_completa.pdf · fig2_travessias_zoom.pdf · fig3_submerso_quantitativo.pdf
DEPS:    pip install pymavlink numpy scipy matplotlib
Coloque log_37, log_498, log_38 (.bin) na mesma pasta.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d
from pymavlink import mavutil

# ══════════════════════════════════════════════════════════════════
# CONVENÇÃO DE CORES  (eixo = cor; experimento = claro/sólido; sim = escuro/tracejado)
# ══════════════════════════════════════════════════════════════════
C = {
    'roll_exp': '#ff8787', 'roll_sim': '#a61e1e',
    'pitch_exp': '#74c0fc', 'pitch_sim': '#0b4a8f',
    'fz_exp': '#adb5bd', 'fz_sim': '#1d3557',
    'fase_ar': '#868e96', 'fase_sub': '#2f9e44', 'fase_em': '#e8590c',
    'evento': '#e03131',
}

# ── parâmetros do modelo: Hydrone real (CAD) + coeficientes identificados ──
P = {
    'm': 10.24975, 'V': 8.32862e-3, 'g': 9.8066, 'rho_w': 997.0, 'z_T': 0.15,
    'Ixx': 0.34767, 'Iyy': 0.41661,
    'Zw': 4.0, 'Kp': 0.50, 'Mq': 0.55, 'Zq': 1.83, 'Kpz': 1.45,
    'BG': 0.0111, 'Drot_ar': 0.05, 'Drot_agua': 0.05, 'D_ar': 0.5, 'D_agua': 150.0,
    'kp_att': 0.05, 'kd_att': 0.18,
}

ENSAIOS = [
    {'bin': 'log_37_UnknownDate.bin',  'fase': 'AR→ÁGUA',  'cor': C['fase_ar']},
    {'bin': 'log_498_UnknownDate.bin', 'fase': 'SUBMERSO', 'cor': C['fase_sub']},
    {'bin': 'log_38_UnknownDate.bin',  'fase': 'ÁGUA→AR',  'cor': C['fase_em']},
]


# ══════════════════════════════════════════════════════════════════
# MODELO  (6-DOF reduzido a heave+roll+pitch, com acoplamento de massa adicionada)
# ══════════════════════════════════════════════════════════════════
def v_sub(z):
    if z >= P['z_T']:  return 0.0
    if z <= -P['z_T']: return P['V']
    return P['V']*(P['z_T']-z)/(2*P['z_T'])

def frac(z):    return v_sub(z)/P['V']
def empuxo(z):  return P['rho_w']*v_sub(z)*P['g']
def peso():     return P['m']*P['g']

def thrust_cmd(t, z, w, alvo):
    T = peso() + 8.0*P['m']*(alvo(t)-z) - 4.0*P['m']*w
    return float(np.clip(max(T, 0.0), 0.0, 4.0*peso()))

def M_massa(z):
    f = frac(z)
    return np.array([[P['m']+P['Zw']*f, P['Kpz']*f,        P['Zq']*f],
                     [P['Kpz']*f,        P['Ixx']+P['Kp']*f, 0.0],
                     [P['Zq']*f,         0.0,               P['Iyy']+P['Mq']*f]])

def simular_travessia(alvo, z0, vel=0.6, t_end=10.0, n=1200):
    """Simulação da travessia (heave -> acoplamento -> atitude). 'vel' = velocidade
    de cruzamento (entrada do modelo; a real é violenta, ver análise)."""
    def dyn(t, s):
        z, w, phi, pr, th, q = s
        F = thrust_cmd(t, z, w, alvo) - peso() + empuxo(z) \
            - ((1-frac(z))*P['D_ar']+frac(z)*P['D_agua'])*w
        drot = (1-frac(z))*P['Drot_ar']+frac(z)*P['Drot_agua']
        rest = lambda a: -P['rho_w']*P['g']*v_sub(z)*P['BG']*np.sin(a)
        Mr = -P['kp_att']*phi-P['kd_att']*pr+rest(phi)-drot*pr
        Mp = -P['kp_att']*th -P['kd_att']*q +rest(th) -drot*q
        acc = np.linalg.solve(M_massa(z), np.array([F, Mr, Mp]))
        return [w, acc[0], pr, acc[1], q, acc[2]]
    sol = solve_ivp(dyn, [0, t_end], [z0, 0, 0, 0, 0, 0], method='DOP853',
                    dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n); z, w, phi, pr, th, q = sol.sol(t)
    az = np.array([(thrust_cmd(ti, zi, wi, alvo)+empuxo(zi)+(-((1-frac(zi))*P['D_ar']
                   + frac(zi)*P['D_agua'])*wi))/P['m'] for ti, zi, wi in zip(t, z, w)])
    return dict(t=t, z=z, phi=np.degrees(phi), theta=np.degrees(th), az=az,
                t_cross=t[np.argmin(np.abs(z))])

def resp_submersa(eixo, ang0=12.0, t_end=30.0):
    """Resposta livre da atitude em regime submerso. Com a inercia adicionada
    e o arrasto rotacional identificados, e SUBAMORTECIDA (oscila)."""
    I = P['Ixx']+P['Kp'] if eixo == 'roll' else P['Iyy']+P['Mq']
    c = P['Drot_agua']+P['kd_att']; k = P['rho_w']*P['g']*P['V']*P['BG']+P['kp_att']
    sol = solve_ivp(lambda t, s: [s[1], (-k*np.sin(s[0])-c*s[1])/I],
                    [0, t_end], [np.radians(ang0), 0], method='DOP853',
                    dense_output=True, rtol=1e-8, atol=1e-8)
    t = np.linspace(0, t_end, 2000); ang = np.degrees(sol.sol(t)[0])
    return t, ang, np.sqrt(k/I), c/(2*np.sqrt(k*I))   # t, ang, wn, zeta


# ══════════════════════════════════════════════════════════════════
# EXPERIMENTO  (logs reais — NUNCA alterados; só alinhados no tempo)
# ══════════════════════════════════════════════════════════════════
def ler(f):
    m = mavutil.mavlink_connection(f)
    baro, att, acc, rcou = [], [], [], []
    while True:
        msg = m.recv_match(blocking=False)
        if msg is None: break
        tp = msg.get_type(); t = getattr(msg, 'TimeUS', 0)/1e6
        if t == 0: continue
        if tp == 'BARO' and getattr(msg, 'I', 0) == 0: baro.append([t, msg.Alt])
        elif tp == 'ATT': att.append([t, msg.Roll, msg.Pitch])
        elif tp == 'IMU' and getattr(msg, 'I', 0) == 0: acc.append([t, msg.AccX, msg.AccY, msg.AccZ])
        elif tp == 'RCOU': rcou.append([t]+[getattr(msg, f'C{i}', np.nan) for i in range(1, 9)])
    return {k: np.array(v) for k, v in [('baro', baro), ('att', att), ('acc', acc), ('rcou', rcou)]}

def detectar_evento(d):
    acc = d['acc']; t = acc[:, 0]; amag = np.linalg.norm(acc[:, 1:4], axis=1)
    var = uniform_filter1d(amag**2, 40)-uniform_filter1d(amag, 40)**2
    if len(d['rcou']):
        pwm = np.interp(t, d['rcou'][:, 0], np.nanmean(d['rcou'][:, 1:9], axis=1))
        cand = [i for i in np.argsort(var)[::-1] if pwm[i] > 1200]
    else:
        cand = list(np.argsort(var)[::-1])
    return t[cand[0]]

def janela_exp(att, t_ev, pre=6, pos=10):
    m = (att[:, 0] >= t_ev-pre) & (att[:, 0] <= t_ev+pos)
    ta = att[m, 0]-t_ev
    base = lambda y: y - y[(ta >= -pre) & (ta < -3)].mean()
    return ta, base(att[m, 1]), base(att[m, 2])

def settling_submerso(sig, t, thr=4.0):
    s = sig - uniform_filter1d(sig, 300); ev = []; i = 20
    while i < len(s)-70:
        if abs(s[i]) > thr and abs(s[i]) > abs(s[i-10]) and abs(s[i]) > abs(s[i+10]):
            pico = abs(s[i]); seg = s[i:i+60]; tseg = t[i:i+60]-t[i]
            idx = np.where(np.abs(seg) < pico/np.e)[0]
            if len(idx) and np.abs(seg[-10:]).mean() < pico*0.5:
                ev.append({'tau': tseg[idx[0]], 'tseg': tseg, 'seg': seg, 'sgn': np.sign(s[i])})
                i += 45
        i += 1
    return ev


# ══════════════════════════════════════════════════════════════════
# FIGURAS
# ══════════════════════════════════════════════════════════════════
def montar_missao():
    """Lê os 3 logs, detecta eventos, monta a timeline mestre e re-zera baros."""
    D = {e['fase']: ler(e['bin']) for e in ENSAIOS}
    t_entry = detectar_evento(D['AR→ÁGUA'])
    t_exit = detectar_evento(D['ÁGUA→AR'])
    sub = D['SUBMERSO']; t_sub0 = min(sub['att'][0, 0], sub['acc'][0, 0])
    T_exit = sub['att'][-1, 0] - t_sub0
    shift = {'AR→ÁGUA': -t_entry, 'SUBMERSO': -t_sub0, 'ÁGUA→AR': -t_exit+T_exit}
    for lbl, s in shift.items():
        for k in ('baro', 'att', 'acc'):
            if len(D[lbl][k]): D[lbl][k][:, 0] += s
    bem = lambda lbl, ta: D[lbl]['baro'][np.argmin(np.abs(D[lbl]['baro'][:, 0]-ta)), 1]
    D['SUBMERSO']['baro'][:, 1] += bem('AR→ÁGUA', 0.0) - bem('SUBMERSO', 0.0)
    D['ÁGUA→AR']['baro'][:, 1] += bem('SUBMERSO', T_exit) - bem('ÁGUA→AR', T_exit)
    jan = {'AR→ÁGUA': (-1e9, 3.0), 'SUBMERSO': (0.0, T_exit), 'ÁGUA→AR': (T_exit-3.0, 1e9)}
    for lbl, (lo, hi) in jan.items():
        for k in ('baro', 'att', 'acc'):
            arr = D[lbl][k]
            if len(arr): D[lbl][k] = arr[(arr[:, 0] >= lo) & (arr[:, 0] <= hi)]
    return D, T_exit


def fig1_missao(D, T_exit, sim_in, sim_out):
    import matplotlib.pyplot as plt, matplotlib.gridspec as gridspec
    fig = plt.figure(figsize=(16, 9.5), facecolor='white')
    fig.suptitle('VALIDAÇÃO HYDRONE — MISSÃO COMPLETA   '
                 'EXPERIMENTO (claro/sólido) × MODELO (escuro/tracejado)',
                 fontsize=14, fontweight='bold')
    gs = gridspec.GridSpec(2, 2, hspace=0.30, wspace=0.16, left=0.06, right=0.97, top=0.90, bottom=0.07)
    ax_b, ax_f = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    ax_r, ax_p = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    for e in ENSAIOS:
        d = D[e['fase']]
        if len(d['baro']): ax_b.plot(d['baro'][:, 0], d['baro'][:, 1], color=e['cor'], lw=1.6, label=e['fase'])
        if len(d['acc']):  ax_f.plot(d['acc'][:, 0], np.linalg.norm(d['acc'][:, 1:4], axis=1)-9.81,
                                     color=C['fz_exp'], lw=0.8)
        if len(d['att']):
            ax_r.plot(d['att'][:, 0], d['att'][:, 1], color=C['roll_exp'], lw=1.1, alpha=.9)
            ax_p.plot(d['att'][:, 0], d['att'][:, 2], color=C['pitch_exp'], lw=1.1, alpha=.9)
    for sim, t0 in [(sim_in, 0.0), (sim_out, T_exit)]:
        ts = sim['t']-sim['t_cross']+t0
        ax_r.plot(ts, sim['phi'], color=C['roll_sim'], lw=2.6, ls='--')
        ax_p.plot(ts, sim['theta'], color=C['pitch_sim'], lw=2.6, ls='--')
        ax_f.plot(ts, sim['az']-9.81, color=C['fz_sim'], lw=2.4, ls='--')

    for ax in (ax_b, ax_f, ax_r, ax_p):
        ax.axvspan(0, T_exit, facecolor='#e7f5ff', alpha=0.5, zorder=0)
        ax.axvline(0, color=C['evento'], ls='--', lw=1.4); ax.axvline(T_exit, color=C['evento'], ls='--', lw=1.4)
        ax.grid(axis='y', color='#f1f3f5'); ax.set_xlabel('t mestre [s]  (0=entrada, %.0f=saída)' % T_exit, fontsize=8)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    ax_b.set_title('BARO RELATIVO (não-calibrado em água) [m]', loc='left', fontweight='bold', fontsize=11)
    ax_b.axhline(0, color='k', lw=.8, alpha=.4); ax_b.legend(fontsize=8, frameon=False, loc='lower right')
    ax_f.set_title('FORÇA VERTICAL: |Acc|−g [m/s²]', loc='left', fontweight='bold', fontsize=11)
    ax_f.plot([], [], color=C['fz_exp'], lw=.8, label='exp'); ax_f.plot([], [], color=C['fz_sim'], lw=2.4, ls='--', label='modelo')
    ax_f.legend(fontsize=8, frameon=False, loc='upper right')
    ax_r.set_title('ROLL [°]  —  exp (claro) × modelo (escuro)', loc='left', fontweight='bold', fontsize=11)
    ax_p.set_title('PITCH [°]  —  exp (claro) × modelo (escuro)', loc='left', fontweight='bold', fontsize=11)
    ax_r.set_ylim(-30, 25); ax_p.set_ylim(-30, 25)
    fig.savefig('fig1_missao_completa.pdf', bbox_inches='tight')
    fig.savefig('fig1_missao_completa.png', dpi=120, bbox_inches='tight'); plt.close(fig)


def fig2_travessias(D, T_exit, sim_in, sim_out):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(14, 8))
    fig.suptitle('TRAVESSIAS EM DETALHE — validação ESTRUTURAL (instante e direção)',
                 fontsize=13, fontweight='bold')
    casos = [('AR→ÁGUA (entrada)', D['AR→ÁGUA']['att'], 0.0, sim_in),
             ('ÁGUA→AR (saída)',   D['ÁGUA→AR']['att'], T_exit, sim_out)]
    for col, (tit, att, t0, sim) in enumerate(casos):
        ta = att[:, 0]-t0; mm = np.abs(ta) < 7
        ta_m, roll_m, pitch_m = ta[mm], att[mm, 1], att[mm, 2]
        ref = (ta_m > -6) & (ta_m < -3)
        b = lambda y: y - (y[ref].mean() if ref.any() else 0.0)
        ts = sim['t']-sim['t_cross']
        ax[0, col].plot(ta_m, b(roll_m), color=C['roll_exp'], lw=1.5, label='Roll EXP')
        ax[0, col].plot(ts, sim['phi'], color=C['roll_sim'], lw=2.6, ls='--', label='Roll SIM')
        ax[1, col].plot(ta_m, b(pitch_m), color=C['pitch_exp'], lw=1.5, label='Pitch EXP')
        ax[1, col].plot(ts, sim['theta'], color=C['pitch_sim'], lw=2.6, ls='--', label='Pitch SIM')
        ax[0, col].set_title(tit, fontweight='bold')
        for row in range(2):
            ax[row, col].axvline(0, color=C['evento'], ls=':', lw=1.2); ax[row, col].set_xlim(-6, 10)
            ax[row, col].grid(alpha=.3); ax[row, col].legend(fontsize=8, frameon=False)
            ax[row, col].set_xlabel('t − travessia [s]')
        ax[0, col].set_ylabel('Roll Δ [°]'); ax[1, col].set_ylabel('Pitch Δ [°]')
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig('fig2_travessias_zoom.pdf', bbox_inches='tight')
    fig.savefig('fig2_travessias_zoom.png', dpi=120, bbox_inches='tight'); plt.close(fig)


def _freq_zeta_real(sig, t):
    """Frequencia dominante (FFT) e zeta efetivo (via overshoot) do sinal real."""
    fs = 1.0/np.median(np.diff(t))
    s = sig - uniform_filter1d(sig, 400); s = s - s.mean()
    f = np.fft.rfftfreq(len(s), d=1/fs); Pw = np.abs(np.fft.rfft(s*np.hanning(len(s))))**2
    band = (f > 0.05) & (f < 2.0); wd = 2*np.pi*f[band][np.argmax(Pw[band])]
    ev = settling_submerso(sig, t)                       # reaproveita o detector de eventos
    osv = []
    for e in ev:
        seg = e['sgn']*e['seg']; pico = abs(seg[0]) if len(seg) else 0
        if pico > 0:
            opp = (-seg).max()/pico                       # overshoot (fracao do pico no sentido oposto)
            if opp > 0.02: osv.append(min(opp, 0.95))
    if osv:
        l = np.log(np.median(osv)); zeta = -l/np.sqrt(np.pi**2 + l**2)
    else:
        zeta = np.nan
    return wd, zeta, s, t

def fig3_submerso():
    import matplotlib.pyplot as plt
    tr, ar_r, wn_mr, z_mr = resp_submersa('roll')
    tp, ar_p, wn_mp, z_mp = resp_submersa('pitch')
    t, roll, pitch = (lambda d: (d['att'][:, 0]-d['att'][0, 0], d['att'][:, 1], d['att'][:, 2]))(ler('log_498_UnknownDate.bin'))
    wd_dr, z_dr, sr, tr_real = _freq_zeta_real(roll, t)
    wd_dp, z_dp, sp, _ = _freq_zeta_real(pitch, t)

    fig, axes = plt.subplots(1, 3, figsize=(17, 5))
    fig.suptitle('FASE SUBMERSA — caráter dinâmico: modelo (subamortecido) × experimento',
                 fontsize=13, fontweight='bold')

    # (1) resposta livre do modelo: agora OSCILA
    ax = axes[0]
    ax.plot(tr, ar_r, color=C['roll_sim'], lw=2.4, label=f'Roll modelo (ζ={z_mr:.2f}, ωn={wn_mr:.2f})')
    ax.plot(tp, ar_p, color=C['pitch_sim'], lw=2.4, ls='--', label=f'Pitch modelo (ζ={z_mp:.2f}, ωn={wn_mp:.2f})')
    ax.axhline(0, color='k', lw=.6, alpha=.4)
    ax.set_xlim(0, 30); ax.set_title('Resposta livre do modelo a 12° (subamortecida)', fontsize=10, fontweight='bold')
    ax.set_xlabel('t [s]'); ax.set_ylabel('Atitude [°]'); ax.legend(fontsize=8, frameon=False); ax.grid(alpha=.3)

    # (2) real (janela) × modelo: mesmo caráter oscilatório
    ax = axes[1]
    m = (tr_real >= 30) & (tr_real <= 80)
    ax.plot(tr_real[m]-30, sr[m], color=C['roll_exp'], lw=1.5, label='Roll experimento (submerso)')
    ip = np.argmax(np.abs(sr[m][:200])); tp0 = (tr_real[m]-30)[ip]; ap0 = sr[m][ip]
    sc = ap0/ar_r[0]
    ax.plot(tr+tp0, ar_r*sc, color=C['roll_sim'], lw=2.4, ls='--', label='Roll modelo (alinhado a um pico)')
    ax.axhline(0, color='k', lw=.6, alpha=.4)
    ax.set_xlim(0, 50); ax.set_title('Experimento × modelo: ambos oscilam', fontsize=10, fontweight='bold')
    ax.set_xlabel('t na fase submersa [s]'); ax.set_ylabel('Roll (rel. à média) [°]')
    ax.legend(fontsize=8, frameon=False); ax.grid(alpha=.3)

    # (3) comparacao de wn e zeta (modelo × dado)
    ax = axes[2]
    x = np.arange(2); w = 0.35
    ax.bar(x-w/2, [wn_mr, z_mr*5], w, color=C['roll_sim'], label='modelo')
    ax.bar(x+w/2, [wd_dr, (z_dr if not np.isnan(z_dr) else 0)*5], w, color=C['roll_exp'], label='dado (roll)')
    ax.set_xticks(x); ax.set_xticklabels(['ωn [rad/s]', 'ζ  (×5)'])
    ax.set_title('Frequência e amortecimento: modelo × dado', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8, frameon=False); ax.grid(axis='y', alpha=.3)
    vals = [(wn_mr, wd_dr), (z_mr*5, (z_dr if not np.isnan(z_dr) else 0)*5)]
    lab = [(f'{wn_mr:.2f}', f'{wd_dr:.2f}'), (f'{z_mr:.2f}', f'{z_dr:.2f}')]
    for i, ((mv, dv), (ml, dl)) in enumerate(zip(vals, lab)):
        ax.text(i-w/2, mv+.03, ml, ha='center', fontsize=8); ax.text(i+w/2, dv+.03, dl, ha='center', fontsize=8)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig('fig3_submerso_quantitativo.pdf', bbox_inches='tight')
    fig.savefig('fig3_submerso_quantitativo.png', dpi=120, bbox_inches='tight'); plt.close(fig)
    return wn_mr, wd_dr, z_mr, z_dr


if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg')
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print("="*64 + "\nVALIDAÇÃO HYDRONE — algoritmo único\n" + "="*64)
    D, T_exit = montar_missao()
    sim_in = simular_travessia(lambda t: 1.0-0.6*t, 1.0)
    sim_out = simular_travessia(lambda t: -3.0+0.6*t, -3.0)
    print(f"Fb/W (CAD) = {P['rho_w']*P['V']/P['m']:.3f}  (afunda suavemente)")
    print(f"Duração submersa detectada = {T_exit:.0f}s")
    fig1_missao(D, T_exit, sim_in, sim_out);    print("  -> fig1_missao_completa.pdf")
    fig2_travessias(D, T_exit, sim_in, sim_out); print("  -> fig2_travessias_zoom.pdf")
    wn_m, wd_d, z_m, z_d = fig3_submerso(); print("  -> fig3_submerso_quantitativo.pdf")
    print("-"*64)
    print(f"SUBMERSO (caráter):  Roll  ωn modelo={wn_m:.2f} × dado={wd_d:.2f} rad/s | "
          f"ζ modelo={z_m:.2f} × dado={z_d:.2f}")
    print("Modelo agora SUBAMORTECIDO (oscila), como o experimento.")
    print("Concluído.")
