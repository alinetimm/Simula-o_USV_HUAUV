"""
PARTE A — Detecção de transição de meio + Sincronização BIN <-> tlog
====================================================================
Resolve dois problemas do analise_transicao.py original:

  (1) O instante de transição era digitado à mão (tlog_time) e plotado sobre a
      timeline do BIN, que tem OUTRA origem de relógio. Aqui o instante é
      DETECTADO do próprio sinal inercial (pico de atividade de |Acc|, gated
      por atividade de motor), porque nesta instrumentação a transição NÃO é
      medida por sensor: SURF.D≡0 e ambos os BARO são internos (~1 atm).

  (2) A sincronização BIN<->tlog é feita de verdade, via SYSTEM_TIME do tlog,
      que mapeia (wallclock do GCS) <-> (time_boot_ms do autopiloto). Como o
      BIN usa TimeUS = tempo de boot, o tlog passa a viver no MESMO relógio do
      BIN. A qualidade do alinhamento é AUTO-VALIDADA por correlação cruzada
      do roll comum (BIN.ATT x tlog.ATTITUDE): se o lag residual ~0, o mapa
      por SYSTEM_TIME está correto.

DEPS: pip install pymavlink numpy scipy matplotlib
"""

import numpy as np
from pymavlink import mavutil
from scipy.ndimage import uniform_filter1d


# ──────────────────────────────────────────────────────────────────
# LEITURA
# ──────────────────────────────────────────────────────────────────
def read_bin(path, types=('ATT', 'IMU', 'RCOU', 'BARO')):
    """Lê um .BIN ArduPilot. Retorna dicionário de arrays em TEMPO DE BOOT
    (TimeUS/1e6, SEM zerar) para permitir sincronização com o tlog."""
    m = mavutil.mavlink_connection(path)
    out = {'att': [], 'acc': [], 'rcou': [], 'baro': []}
    while True:
        msg = m.recv_match(type=list(types), blocking=False)
        if msg is None:
            break
        t = msg.TimeUS / 1e6
        tp = msg.get_type()
        if tp == 'ATT':
            out['att'].append([t, msg.Roll, msg.Pitch, msg.Yaw])
        elif tp == 'IMU' and getattr(msg, 'I', 0) == 0:
            out['acc'].append([t, msg.AccX, msg.AccY, msg.AccZ])
        elif tp == 'RCOU':
            ch = [getattr(msg, f'C{i}', np.nan) for i in range(1, 9)]
            out['rcou'].append([t] + ch)
        elif tp == 'BARO' and getattr(msg, 'I', 0) == 0:
            out['baro'].append([t, msg.Alt, getattr(msg, 'Press', np.nan)])
    return {k: np.array(v) for k, v in out.items()}


def read_tlog_attitude(path):
    """Lê ATTITUDE + SYSTEM_TIME de um .tlog. Usa SYSTEM_TIME para converter o
    wallclock do GCS de cada ATTITUDE em TEMPO DE BOOT do autopiloto (o mesmo
    relógio do BIN). Retorna (t_boot, roll_deg, pitch_deg)."""
    m = mavutil.mavlink_connection(path)
    att_wall, att_rp, st = [], [], []
    while True:
        msg = m.recv_match(type=['ATTITUDE', 'SYSTEM_TIME'], blocking=False)
        if msg is None:
            break
        tp = msg.get_type()
        if tp == 'ATTITUDE':
            att_wall.append(msg._timestamp)
            att_rp.append([np.degrees(msg.roll), np.degrees(msg.pitch)])
        elif tp == 'SYSTEM_TIME':
            st.append([msg._timestamp, msg.time_boot_ms / 1e3])
    att_wall = np.array(att_wall); att_rp = np.array(att_rp); st = np.array(st)
    if len(st) < 2:
        raise RuntimeError("tlog sem SYSTEM_TIME suficiente para sincronizar.")
    # mapa wallclock -> boot (interpolação linear robusta; SYSTEM_TIME é monotônico)
    order = np.argsort(st[:, 0])
    t_boot = np.interp(att_wall, st[order, 0], st[order, 1])
    return t_boot, att_rp[:, 0], att_rp[:, 1]


# ──────────────────────────────────────────────────────────────────
# DETECÇÃO DA TRANSIÇÃO
# ──────────────────────────────────────────────────────────────────
def detect_transicao(d, search=None, var_win=40, rcou_gate=1200, top=3):
    """Detecta candidatos a instante de transição de meio a partir da ATIVIDADE
    INERCIAL. A travessia da interface ar-água gera um pico de impacto/turbulência
    na aceleração; usamos a VARIÂNCIA MÓVEL de |Acc| como detector, pois o baro
    não vê a água e o SURF não fornece profundidade.

    Para não disparar em ruído de IMU com motor desligado, os candidatos são
    GATED por atividade de motor (RCOU médio > rcou_gate na vizinhança).

    Parameters
    ----------
    d        : dict de read_bin (precisa de 'acc' e 'rcou').
    search   : (lo, hi) em tempo de boot p/ restringir; None = log inteiro.
    var_win  : janela (amostras) da variância móvel de |Acc|.
    rcou_gate: PWM médio mínimo p/ considerar "propulsado".
    top      : nº de candidatos retornados (ordenados por intensidade).

    Returns
    -------
    lista de dicts: {t_boot, var, rcou_local}  (ordenada por var desc.)
    """
    acc, rcou = d['acc'], d['rcou']
    t = acc[:, 0]
    amag = np.sqrt(acc[:, 1]**2 + acc[:, 2]**2 + acc[:, 3]**2)
    var = uniform_filter1d(amag**2, var_win) - uniform_filter1d(amag, var_win)**2

    lo = t[0] if search is None else max(t[0], search[0])
    hi = t[-1] if search is None else min(t[-1], search[1])
    in_win = (t >= lo) & (t <= hi)

    # PWM médio das 8 saídas, reamostrado no tempo da IMU
    pwm = np.nanmean(rcou[:, 1:], axis=1)
    pwm_i = np.interp(t, rcou[:, 0], pwm)

    # picos locais de variância: pega máximos separados por >= var_win*dt
    cand = []
    order = np.argsort(var)[::-1]
    dt = np.median(np.diff(t))
    min_sep = var_win * dt * 2
    for i in order:
        if not in_win[i]:
            continue
        if pwm_i[i] < rcou_gate:           # gate por atividade de motor
            continue
        if all(abs(t[i] - c['t_boot']) > min_sep for c in cand):
            cand.append({'t_boot': float(t[i]), 'var': float(var[i]),
                         'rcou_local': float(pwm_i[i])})
        if len(cand) >= top:
            break
    return cand


# ──────────────────────────────────────────────────────────────────
# SINCRONIZAÇÃO E AUTO-VALIDAÇÃO
# ──────────────────────────────────────────────────────────────────
def sync_check(d_bin, tlog_path, dof='roll', fs=20.0, max_lag=5.0):
    """Valida o alinhamento BIN<->tlog. Ambos já vivem no tempo de boot (o tlog
    via SYSTEM_TIME). Reamostra o sinal de atitude comum em grade uniforme e
    cruza-correlaciona p/ medir o LAG RESIDUAL. Lag ~0 confirma que o mapa por
    SYSTEM_TIME está correto; lag != 0 indica relógios distintos (ex.: 2ª
    Pixhawk) — nesse caso o próprio lag é a correção a aplicar."""
    tb, tr, tp = read_tlog_attitude(tlog_path)
    col = 1 if dof == 'roll' else 2
    bb, bv = d_bin['att'][:, 0], d_bin['att'][:, col]
    sb = tr if dof == 'roll' else tp

    t0 = max(bb[0], tb[0]); t1 = min(bb[-1], tb[-1])
    grid = np.arange(t0, t1, 1.0 / fs)
    x = np.interp(grid, bb, bv); y = np.interp(grid, tb, sb)
    x = x - x.mean(); y = y - y.mean()

    lags = np.arange(-int(max_lag * fs), int(max_lag * fs) + 1)
    corr = np.array([np.corrcoef(x[max(0, l):len(x)+min(0, l)],
                                 y[max(0, -l):len(y)+min(0, -l)])[0, 1]
                     if len(x) - abs(l) > 10 else 0.0 for l in lags])
    best = lags[np.nanargmax(corr)]
    return {'lag_s': best / fs, 'rho': float(np.nanmax(corr)),
            'overlap_s': float(t1 - t0)}


# ──────────────────────────────────────────────────────────────────
# DEMO
# ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    ensaios = [
        ('log_37_UnknownDate.bin', '2026-05-11_16-37-09.tlog', 'AR->ÁGUA'),
        ('log_38_UnknownDate.bin', '2026-05-11_16-41-20.tlog', 'ÁGUA->AR'),
    ]
    for binf, tlogf, lbl in ensaios:
        print(f"\n===== {lbl}  ({binf}) =====")
        d = read_bin(binf)
        print(f"  BIN boot: [{d['att'][0,0]:.1f}, {d['att'][-1,0]:.1f}] s")
        cand = detect_transicao(d)
        print("  Candidatos a transição (gated por motor):")
        for k, c in enumerate(cand):
            print(f"    #{k+1}  t_boot={c['t_boot']:.1f}s  var|Acc|={c['var']:.1f}  "
                  f"PWM_local={c['rcou_local']:.0f}")
        if os.path.exists(tlogf):
            s = sync_check(d, tlogf)
            print(f"  Sync BIN<->tlog (SYSTEM_TIME): lag residual={s['lag_s']:+.2f}s  "
                  f"ρ={s['rho']:.2f}  overlap={s['overlap_s']:.0f}s")
            if abs(s['lag_s']) < 0.5:
                print("    -> alinhamento por SYSTEM_TIME VÁLIDO (mesmo relógio).")
            else:
                print(f"    -> aplicar deslocamento de {s['lag_s']:+.2f}s ao tlog.")
