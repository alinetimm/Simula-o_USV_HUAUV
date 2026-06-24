"""
plots/generate_results.py — Geração dos PDFs (identidade visual única)
=======================================================================
Mesma identidade visual em todos os gráficos (fonte, espessura, escala, limites,
grid, estilo) para que os overlays sejam coerentes. Três colunas por figura:

    [força específica vertical | roll | pitch]     (linhas: AR->ÁGUA, ÁGUA->AR)

CORREÇÃO: a 1ª coluna agora é FORÇA ESPECÍFICA VERTICAL (a mesma grandeza nos
dois lados — ver data/process_data), não mais |a|-g vs aceleração simulada.

Quando há overlay, a curva simulada é deslocada pelo LAG estimado (explicitamente,
e anotado no painel) — o deslocamento temporal não é escondido.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.size': 11, 'axes.titlesize': 12,
    'axes.labelsize': 11, 'legend.fontsize': 9, 'figure.titlesize': 15,
    'axes.grid': True, 'grid.color': '#dee2e6', 'grid.linewidth': 0.8,
    'axes.spines.top': False, 'axes.spines.right': False,
})
COR_SIM = '#1864ab'
COR_EXP = '#e8590c'
COR_EVT = '#c92a2a'

LINHAS = ['AR -> AGUA', 'AGUA -> AR']
COLUNAS = [('sf_up', 'Forca especifica vertical  [m/s2]', (-40, 40)),
           ('roll', 'Roll  [graus]', (-25, 25)),
           ('pitch', 'Pitch [graus]', (-25, 25))]
XLIM = (-6, 10)


def _eixo_x(d, chave):
    """Eixo de tempo correto por canal (sf_up no tempo do IMU; roll/pitch na ATT
    para experimento; para simulação tudo compartilha 't')."""
    if 't_sf' in d and chave == 'sf_up':
        return d['t_sf']
    if 't_att' in d and chave in ('roll', 'pitch'):
        return d['t_att']
    return d['t']


def _lag_text(item):
    """Texto honesto de alinhamento a partir de um float (lag) ou de um dict de
    align_sim_exp ({lag_s, rho, amp_ratio, aligned})."""
    if isinstance(item, dict):
        if not item.get('aligned', False):
            amp = item.get('amp_ratio', float('nan'))
            extra = f", amp={amp:.1f}x" if np.isfinite(amp) else ''
            return f"sem corr. (ρ={item.get('rho', float('nan')):.2f}{extra})", 0.0
        return f"lag={item['lag_s']:+.2f}s (ρ={item.get('rho', float('nan')):.2f})", item['lag_s']
    return (f"lag={item:+.2f}s" if abs(item) > 1e-3 else ''), float(item)


def figura(nome_arquivo, titulo, sim=None, exp=None, lags=None):
    """Desenha a figura 2x3. sim/exp são dicts já detrendados (process_data).
    lags: dict {linha: {canal: float|align_dict}}. Quando o alinhamento não é
    significativo (ρ baixo / lag no teto), a curva simulada NÃO é deslocada e o
    painel marca 'sem corr.' — o lag-artefato deixa de enganar."""
    lags = lags or {}
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2))
    fig.suptitle(titulo, fontweight='bold')
    for r, linha in enumerate(LINHAS):
        s = sim[linha] if (sim and linha in sim) else None
        e = exp[linha] if (exp and linha in exp) else None
        lg = lags.get(linha, {}) if isinstance(lags.get(linha, {}), dict) else {}
        for c, (chave, rotulo, ylim) in enumerate(COLUNAS):
            ax = axes[r, c]
            if e is not None:
                ax.plot(_eixo_x(e, chave), e[chave], color=COR_EXP, lw=1.4,
                        ls='-', label='Experimento (real)')
            if s is not None:
                txt, lag = _lag_text(lg.get(chave, 0.0))
                ax.plot(s['t'] + lag, s[chave], color=COR_SIM, lw=2.4, ls='--',
                        label='Simulacao (modelo)')
                if e is not None and txt:
                    ax.text(0.02, 0.04, txt, transform=ax.transAxes,
                            fontsize=8, color=COR_SIM)
            ax.axvline(0, color=COR_EVT, ls=':', lw=1.4, label='Travessia (t=0)')
            ax.set_xlim(*XLIM); ax.set_ylim(*ylim)
            ax.set_xlabel('Tempo relativo a travessia [s]')
            if c == 0:
                ax.set_ylabel(linha, fontweight='bold')
            ax.set_title(rotulo, fontsize=10)
            if r == 0 and c == 2:
                h, l = ax.get_legend_handles_labels()
                ax.legend(h, l, loc='upper right', framealpha=0.9)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(nome_arquivo, bbox_inches='tight')
    plt.close(fig)
    return nome_arquivo


def main():
    """Gera os PDFs de validação a partir dos logs .bin na pasta corrente.

    Requer log_37_UnknownDate.bin (AR->ÁGUA) e log_38_UnknownDate.bin (ÁGUA->AR).
    Usa opcionalmente synchronize.py (alinhamento) e metrics.py (métricas CSV).
    """
    import os
    import sys
    from scipy.integrate import solve_ivp
    from scipy.ndimage import uniform_filter1d

    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    # ── Parâmetros (Hydrone CAD + coef. identificados) ───────────────
    _P = {
        'm': 10.24975, 'V': 8.32862e-3, 'g': 9.8066, 'rho_w': 997.0,
        'z_T': 0.15, 'Ixx': 0.34767, 'Iyy': 0.41661,
        'Zw': 4.0, 'Kp': 0.50, 'Mq': 0.55, 'Zq': 1.83, 'Kpz': 1.45,
        'BG': 0.0111, 'Drot_ar': 0.05, 'Drot_agua': 0.05,
        'D_ar': 0.5, 'D_agua': 150.0, 'kp_att': 0.05, 'kd_att': 0.18,
    }
    _LOGS = {'AR -> AGUA': 'log_37_UnknownDate.bin',
             'AGUA -> AR': 'log_38_UnknownDate.bin'}
    _ALVOS = {'AR -> AGUA': (lambda t: 1.0 - 0.25 * t, 1.0),
              'AGUA -> AR': (lambda t: -3.0 + 0.30 * t, -3.0)}

    # ── Modelo ───────────────────────────────────────────────────────
    def _vs(z):
        if z >= _P['z_T']:  return 0.0
        if z <= -_P['z_T']: return _P['V']
        return _P['V'] * (_P['z_T'] - z) / (2 * _P['z_T'])

    def _fr(z):  return _vs(z) / _P['V']
    def _emp(z): return _P['rho_w'] * _vs(z) * _P['g']
    def _peso(): return _P['m'] * _P['g']

    def _Mm(z):
        f = _fr(z)
        return np.array([[_P['m'] + _P['Zw']*f,  _P['Kpz']*f,            _P['Zq']*f],
                         [_P['Kpz']*f,            _P['Ixx'] + _P['Kp']*f, 0.0],
                         [_P['Zq']*f,             0.0,            _P['Iyy'] + _P['Mq']*f]])

    def _thr(t, z, w, alvo):
        T = _peso() + 8.0*_P['m']*(alvo(t)-z) - 4.0*_P['m']*w
        return float(np.clip(max(T, 0.0), 0.0, 4.0*_peso()))

    def _simular(alvo, z0, t_end=18.0, n=1800):
        def dyn(t, s):
            z, w, phi, pr, th, q = s
            T = _thr(t, z, w, alvo)
            f = _fr(z)
            F = T - _peso() + _emp(z) - ((1-f)*_P['D_ar'] + f*_P['D_agua'])*w
            drot = (1-f)*_P['Drot_ar'] + f*_P['Drot_agua']
            rest = lambda a: -_P['rho_w']*_P['g']*_vs(z)*_P['BG']*np.sin(a)
            Mr = -_P['kp_att']*phi - _P['kd_att']*pr + rest(phi) - drot*pr
            Mp = -_P['kp_att']*th  - _P['kd_att']*q  + rest(th)  - drot*q
            acc = np.linalg.solve(_Mm(z), np.array([F, Mr, Mp]))
            return [w, acc[0], pr, acc[1], q, acc[2]]
        sol = solve_ivp(dyn, [0, t_end], [z0, 0, 0, 0, 0, 0],
                        method='DOP853', dense_output=True,
                        rtol=1e-7, atol=1e-7, max_step=0.02)
        t = np.linspace(0, t_end, n)
        z, w, phi, pr, th, q = sol.sol(t)
        az = np.array([(_thr(ti, zi, wi, alvo) + _emp(zi) -
                        ((1-_fr(zi))*_P['D_ar'] + _fr(zi)*_P['D_agua'])*wi) / _P['m']
                       for ti, zi, wi in zip(t, z, w)])
        t_cross = t[np.argmin(np.abs(z))]
        tc = t - t_cross
        ref = (tc >= XLIM[0]) & (tc < -1.0)
        sf_base = az[ref].mean() if ref.any() else _P['g']
        return {'t': tc, 'sf_up': az - sf_base,
                'roll': np.degrees(phi), 'pitch': np.degrees(th)}

    # ── Leitura de logs ──────────────────────────────────────────────
    def _read(path):
        from pymavlink import mavutil
        m = mavutil.mavlink_connection(path)
        att, acc, rcou = [], [], []
        while True:
            msg = m.recv_match(type=['ATT', 'IMU', 'RCOU'], blocking=False)
            if msg is None:
                break
            t = msg.TimeUS / 1e6; tp = msg.get_type()
            if tp == 'ATT':
                att.append([t, msg.Roll, msg.Pitch])
            elif tp == 'IMU' and getattr(msg, 'I', 0) == 0:
                acc.append([t, msg.AccX, msg.AccY, msg.AccZ])
            elif tp == 'RCOU':
                rcou.append([t] + [getattr(msg, f'C{i}', np.nan) for i in range(1, 9)])
        return {k: np.array(v) for k, v in [('att', att), ('acc', acc), ('rcou', rcou)]}

    def _detect(d):
        acc, rcou = d['acc'], d['rcou']
        t = acc[:, 0]; amag = np.linalg.norm(acc[:, 1:4], axis=1)
        var = (uniform_filter1d(amag**2, 40)
               - uniform_filter1d(amag, 40)**2)
        pwm = np.interp(t, rcou[:, 0], np.nanmean(rcou[:, 1:], axis=1))
        cand = [i for i in np.argsort(var)[::-1] if pwm[i] > 1200]
        return t[cand[0]]

    def _proc_exp(d, t_tr, pre=6.0, pos=10.0):
        att, acc = d['att'], d['acc']
        mi = (acc[:, 0] >= t_tr - pre) & (acc[:, 0] <= t_tr + pos)
        t_sf = acc[mi, 0] - t_tr
        amag = np.linalg.norm(acc[mi, 1:4], axis=1)
        ref_sf = (t_sf >= -pre) & (t_sf < -1.0)
        sf_up = amag - (amag[ref_sf].mean() if ref_sf.any() else amag.mean())
        ma = (att[:, 0] >= t_tr - pre) & (att[:, 0] <= t_tr + pos)
        t_att = att[ma, 0] - t_tr
        roll, pitch = att[ma, 1], att[ma, 2]
        ref_att = (t_att >= -pre) & (t_att < -1.0)
        roll = roll - (roll[ref_att].mean() if ref_att.any() else 0.0)
        pitch = pitch - (pitch[ref_att].mean() if ref_att.any() else 0.0)
        return {'t_sf': t_sf, 'sf_up': sf_up, 't_att': t_att,
                'roll': roll, 'pitch': pitch}

    # ── Pipeline ─────────────────────────────────────────────────────
    try:
        from synchronize import align_sim_exp as _align
        _has_sync = True
    except ImportError:
        _has_sync = False

    sim, exp, lags = {}, {}, {}
    for linha in LINHAS:
        binf = _LOGS[linha]
        if not os.path.exists(binf):
            print(f'[AVISO] {binf} nao encontrado — {linha!r} ignorada.')
            continue
        alvo_fn, z0 = _ALVOS[linha]
        print(f'  Processando {binf} ...')
        d = _read(binf)
        t_tr = _detect(d)
        print(f'  Transicao detectada em t={t_tr:.1f}s')
        exp[linha] = _proc_exp(d, t_tr)
        sim[linha] = _simular(alvo_fn, z0)
        if _has_sync:
            lags[linha] = {ch: _align(sim[linha], exp[linha], channel=ch)
                           for ch in ('sf_up', 'roll', 'pitch')}

    if not exp:
        print('Nenhum log encontrado. Coloque log_37_UnknownDate.bin '
              'e log_38_UnknownDate.bin na mesma pasta.')
        sys.exit(1)

    # ── Figuras ──────────────────────────────────────────────────────
    figura('overlay_sim_vs_exp.pdf',
           'OVERLAY — Simulacao Hydrone CAD  x  Experimento Real',
           sim=sim, exp=exp, lags=lags)
    print('  -> overlay_sim_vs_exp.pdf')

    if len(sim) == len(LINHAS):
        figura('simulacao_hydrone.pdf',
               'SIMULACAO — Hydrone CAD',
               sim=sim)
        print('  -> simulacao_hydrone.pdf')

    figura('experimento.pdf',
           'EXPERIMENTO — Hydrone (dados reais)',
           exp=exp)
    print('  -> experimento.pdf')

    # ── Métricas (opcional) ──────────────────────────────────────────
    try:
        from metrics import build_table, table_to_csv, print_table
        rows = []
        for linha in LINHAS:
            if linha in exp and linha in sim:
                rows.extend(build_table(linha, exp[linha], sim[linha],
                                        lags.get(linha, {})))
        if rows:
            table_to_csv(rows, 'metricas_validacao.csv')
            print_table(rows)
            print('  -> metricas_validacao.csv')
    except ImportError:
        pass

    print('\nConcluido.')


if __name__ == '__main__':
    main()


def figura_submerso(nome_arquivo, titulo, exp_sub, sim_sub=None):
    """Figura do regime SUBMERSO (natação, log_498): 1x3 (roll, pitch, força
    específica). O experimento é o sinal real submerso; a simulação, se dada, é
    a RESPOSTA LIVRE do modelo (mesma classe de modo, excitação diferente) —
    comparação ESTRUTURAL/modal, não ponto-a-ponto."""
    cols = [('roll', 'Roll  [graus]'), ('pitch', 'Pitch [graus]'),
            ('sf_up', 'Forca especifica vertical  [m/s2]')]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    fig.suptitle(titulo, fontweight='bold')
    for ax, (chave, rotulo) in zip(axes, cols):
        tx = exp_sub['t_sf'] if chave == 'sf_up' else exp_sub['t_att']
        ax.plot(tx, exp_sub[chave], color=COR_EXP, lw=1.2, label='Experimento (real)')
        if sim_sub is not None and chave in sim_sub:
            ax.plot(sim_sub['t'], sim_sub[chave], color=COR_SIM, lw=2.0, ls='--',
                    label='Modelo (resposta livre)')
        ax.set_xlabel('Tempo na janela submersa [s]')
        ax.set_title(rotulo, fontsize=10)
        ax.legend(loc='upper right', framealpha=0.9)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(nome_arquivo, bbox_inches='tight')
    plt.close(fig)
    return nome_arquivo
