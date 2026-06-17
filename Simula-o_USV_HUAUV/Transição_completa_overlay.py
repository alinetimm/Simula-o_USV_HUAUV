"""
ensaio_completo_overlay.py — MISSÃO COMPLETA com modelo sobreposto
===================================================================
Versão integrada da figura da equipe (aéreo -> submerso -> emersão) com rigor:
  - eventos de travessia DETECTADOS (pico de variância de |Acc|), não digitados
  - barômetros (I=0) RE-ZERADOS nas emendas (remove os saltos de referência)
  - modelo do Hydrone (CAD) SOBREPOSTO nas duas travessias
  - fase submersa (log_498) incluída como dado; baro rotulado NÃO-CALIBRADO

Nota física: em água o BARO[I=0] vê ~cm de coluna d'água lidos pela fórmula do
ar -> a escala em metros é qualitativa, não profundidade real. Por isso o eixo
submerso é "baro relativo (não-calibrado)".
"""

import os
import numpy as np
from scipy.ndimage import uniform_filter1d
from pymavlink import mavutil
import hydrone_validacao as HV   # reutiliza o modelo consolidado (P, simular)

FASES = [
    {'bin': 'log_37_UnknownDate.bin',  'lbl': 'AR→ÁGUA',  'evt': 'entrada'},
    {'bin': 'log_498_UnknownDate.bin', 'lbl': 'SUBMERSO', 'evt': None},
    {'bin': 'log_38_UnknownDate.bin',  'lbl': 'ÁGUA→AR',  'evt': 'saida'},
]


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
    """Instante do impacto (pico de variância de |Acc| com motores ativos)."""
    acc = d['acc']; t = acc[:, 0]; amag = np.linalg.norm(acc[:, 1:4], axis=1)
    var = uniform_filter1d(amag**2, 40)-uniform_filter1d(amag, 40)**2
    if len(d['rcou']):
        pwm = np.interp(t, d['rcou'][:, 0], np.nanmean(d['rcou'][:, 1:9], axis=1))
        cand = [i for i in np.argsort(var)[::-1] if pwm[i] > 1200]
    else:
        cand = list(np.argsort(var)[::-1])
    return t[cand[0]]


if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.gridspec as gridspec
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    D = {}
    for ph in FASES:
        D[ph['lbl']] = ler(ph['bin'])

    # ── timeline mestre: entrada=0, saída=T_exit (=duração submersa) ──
    t_entry = detectar_evento(D['AR→ÁGUA'])
    t_exit_raw = detectar_evento(D['ÁGUA→AR'])
    sub = D['SUBMERSO']
    t_sub0 = min(sub['att'][0, 0], sub['acc'][0, 0])
    T_exit = (sub['att'][-1, 0] - t_sub0)         # duração do log submerso -> saída

    shift = {'AR→ÁGUA': -t_entry, 'SUBMERSO': -t_sub0 + 0.0, 'ÁGUA→AR': -t_exit_raw + T_exit}
    for lbl, s in shift.items():
        for key in ('baro', 'att', 'acc'):
            if len(D[lbl][key]): D[lbl][key][:, 0] += s

    # ── re-zerar baro nas emendas (continuidade, remove saltos) ──
    def baro_em(lbl, t_alvo):
        b = D[lbl]['baro']; i = np.argmin(np.abs(b[:, 0]-t_alvo)); return b[i, 1]
    # referência: AR→ÁGUA mantém seu zero; deslocar submerso p/ casar em t=0
    off_sub = baro_em('AR→ÁGUA', 0.0) - baro_em('SUBMERSO', 0.0)
    D['SUBMERSO']['baro'][:, 1] += off_sub
    off_ex = baro_em('SUBMERSO', T_exit) - baro_em('ÁGUA→AR', T_exit)
    D['ÁGUA→AR']['baro'][:, 1] += off_ex

    # ── recortar cada log à sua janela (remove sobreposição entre logs) ──
    janela = {'AR→ÁGUA': (-1e9, 3.0), 'SUBMERSO': (0.0, T_exit), 'ÁGUA→AR': (T_exit-3.0, 1e9)}
    for lbl, (lo, hi) in janela.items():
        for key in ('baro', 'att', 'acc'):
            arr = D[lbl][key]
            if len(arr):
                msk = (arr[:, 0] >= lo) & (arr[:, 0] <= hi)
                D[lbl][key] = arr[msk]

    # ── simulações do modelo nas duas travessias ──
    p = HV.P('cad')
    sim_in = HV.simular(p, lambda t: 1.0-0.6*t, 1.0, t_end=10)     # entrada (cruzamento mais realista)
    sim_out = HV.simular(p, lambda t: -3.0+0.6*t, -3.0, t_end=10)  # saída

    # ════════════════ FIGURA ════════════════
    fig = plt.figure(figsize=(17, 10), facecolor='white')
    fig.suptitle('ENSAIO COMPLETO — EXPERIMENTO (claro/sólido) × SIMULAÇÃO (escuro/tracejado)\n'
                 'eventos detectados · baros re-zerados · modelo nas travessias',
                 fontsize=14, fontweight='bold')
    gs = gridspec.GridSpec(2, 2, hspace=0.28, wspace=0.16, left=0.06, right=0.97, top=0.88, bottom=0.07)
    ax_alt, ax_att = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    ax_acc, ax_rp = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    cores = {'AR→ÁGUA': '#868e96', 'SUBMERSO': '#2f9e44', 'ÁGUA→AR': '#e8590c'}
    for lbl in cores:
        b, a, ac = D[lbl]['baro'], D[lbl]['att'], D[lbl]['acc']
        if len(b): ax_alt.plot(b[:, 0], b[:, 1], color=cores[lbl], lw=1.4, label=lbl)
        if len(a):
            ax_att.plot(a[:, 0], a[:, 1], color='#ff8787', lw=1.1, alpha=.85)   # roll exp (vermelho claro)
            ax_att.plot(a[:, 0], a[:, 2], color='#74c0fc', lw=1.1, alpha=.85)   # pitch exp (azul claro)
        if len(ac): ax_acc.plot(ac[:, 0], np.linalg.norm(ac[:, 1:4], axis=1)-9.81,
                                color='#495057', lw=0.8, alpha=.8)

    # modelo sobreposto nas travessias (att) e no detalhe roll/pitch
    for sim, t0, lbl in [(sim_in, 0.0, 'entrada'), (sim_out, T_exit, 'saída')]:
        ts = sim['t']-sim['t_cross']+t0
        ax_att.plot(ts, sim['phi'], color='#a61e1e', lw=2.6, ls='--')      # roll sim (vermelho escuro)
        ax_att.plot(ts, sim['theta'], color='#0b4a8f', lw=2.6, ls='--')     # pitch sim (azul escuro)

    # painel detalhe: travessia de entrada, modelo x dado
    a = D['AR→ÁGUA']['att']; m = np.abs(a[:, 0]) < 6
    ax_rp.plot(a[m, 0], a[m, 1]-a[(a[:, 0] > -6) & (a[:, 0] < -3), 1].mean(), '#ff8787', lw=1.6, label='Roll EXPERIMENTO')
    ax_rp.plot(sim_in['t']-sim_in['t_cross'], sim_in['phi'], '#a61e1e', lw=2.6, ls='--', label='Roll SIMULAÇÃO')
    ax_rp.set_xlim(-6, 10); ax_rp.set_title('DETALHE: travessia de entrada (roll)', loc='left', fontsize=11, fontweight='bold')
    ax_rp.set_ylabel('Roll Δ [°]'); ax_rp.legend(fontsize=8, frameon=False)

    for ax in (ax_alt, ax_att, ax_acc, ax_rp):
        ax.axvspan(0, T_exit, facecolor='#e7f5ff', alpha=0.5, zorder=0)
        ax.axvline(0, color='#e03131', ls='--', lw=1.5); ax.axvline(T_exit, color='#e03131', ls='--', lw=1.5)
        ax.grid(axis='y', color='#f1f3f5'); ax.set_xlabel('t mestre [s]  (0=entrada, %.0f=saída)' % T_exit, fontsize=8)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)

    ax_alt.set_title('BARO RELATIVO (não-calibrado em água) [m]', loc='left', fontsize=11, fontweight='bold')
    ax_alt.legend(fontsize=8, frameon=False, loc='lower right')
    ax_alt.axhline(0, color='k', lw=.8, alpha=.4)
    ax_att.set_title('ATITUDE — EXP (claro/fino) × SIM (escuro/tracejado) [°]', loc='left', fontsize=11, fontweight='bold')
    ax_att.set_ylim(-40, 30)
    ax_att.plot([], [], '#ff8787', lw=1.1, label='Roll EXP (claro/fino)')
    ax_att.plot([], [], '#74c0fc', lw=1.1, label='Pitch EXP (claro/fino)')
    ax_att.plot([], [], '#a61e1e', ls='--', lw=2.6, label='Roll SIM (escuro/tracejado)')
    ax_att.plot([], [], '#0b4a8f', ls='--', lw=2.6, label='Pitch SIM (escuro/tracejado)')
    ax_att.legend(fontsize=7, frameon=False, ncol=2, loc='lower right')
    ax_acc.set_title('|ACELERAÇÃO| − g  [m/s²]  (picos = impactos)', loc='left', fontsize=11, fontweight='bold')

    plt.savefig('ensaio_completo_overlay.png', dpi=120, bbox_inches='tight')
    print(f"t_entrada(log_37)={t_entry:.1f}s  t_saída(log_38)={t_exit_raw:.1f}s  dur_submersa={T_exit:.0f}s")
    print(f"offset baro submerso={off_sub:+.1f}m  offset baro saída={off_ex:+.1f}m")
    print("Salvo: ensaio_completo_overlay.png")