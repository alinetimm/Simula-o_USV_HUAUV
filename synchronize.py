"""
validation/synchronize.py — Alinhamento temporal honesto
=========================================================
Dois alinhamentos, ambos por CORRELAÇÃO CRUZADA, com o LAG REPORTADO (nunca
escondido no gráfico):

  1) sync_bin_tlog : valida o relógio BIN<->tlog (Parte A). Ambos já em tempo de
     boot via SYSTEM_TIME; o lag residual mede a qualidade do mapa. ~0 => OK.

  2) align_sim_exp : alinha SIMULAÇÃO e EXPERIMENTO pelo MESMO critério físico —
     maximizar a correlação cruzada de um observável comum (força específica
     vertical, ou roll). Corrige a inconsistência do monólito (exp ancorado no
     pico de impacto, sim em z=0). O lag resultante é devolvido e REPORTADO.

Nenhum dos dois desloca dados "por baixo"; o deslocamento é um número explícito.
"""

import numpy as np


def _xcorr_lag(t_a, a, t_b, b, fs, max_lag=4.0):
    """Lag [s] que maximiza a correlação cruzada de a(t) vs b(t). Positivo => b
    atrasado em relação a a. Reamostra ambos numa grade comum a 'fs' Hz."""
    t0 = max(t_a[0], t_b[0]); t1 = min(t_a[-1], t_b[-1])
    if t1 - t0 < 1.0:
        return 0.0, 0.0
    grid = np.arange(t0, t1, 1.0 / fs)
    x = np.interp(grid, t_a, a); y = np.interp(grid, t_b, b)
    x = x - x.mean(); y = y - y.mean()
    if x.std() < 1e-9 or y.std() < 1e-9:
        return 0.0, 0.0
    lags = np.arange(-int(max_lag * fs), int(max_lag * fs) + 1)
    corr = []
    for l in lags:
        if l >= 0:
            xx, yy = x[l:], y[:len(y) - l] if l > 0 else y
        else:
            xx, yy = x[:l], y[-l:]
        n = min(len(xx), len(yy))
        if n < 10:
            corr.append(0.0); continue
        c = np.corrcoef(xx[:n], yy[:n])[0, 1]
        corr.append(0.0 if np.isnan(c) else c)
    corr = np.array(corr)
    k = int(np.argmax(corr))
    return lags[k] / fs, float(corr[k])


def sync_bin_tlog(raw_bin, tlog_path, dof='roll', fs=20.0, max_lag=5.0):
    """Lag residual BIN<->tlog (deveria ser ~0 se SYSTEM_TIME está correto)."""
    from read_logs import read_tlog_attitude
    tb, tr, tp = read_tlog_attitude(tlog_path)
    col = 1 if dof == 'roll' else 2
    sb = tr if dof == 'roll' else tp
    lag, rho = _xcorr_lag(raw_bin['att'][:, 0], raw_bin['att'][:, col],
                          tb, sb, fs, max_lag)
    return {'lag_s': lag, 'rho': rho}


def _amp_ratio(t_a, a, t_b, b, lag, fs):
    """Razão de amplitude (std_sim / std_exp) na janela comum, no lag dado.
    Correlação é CEGA À AMPLITUDE (ρ≈1 mesmo com modelo 5× menor); esta razão
    fecha esse buraco."""
    t0 = max(t_a[0], t_b[0] + lag); t1 = min(t_a[-1], t_b[-1] + lag)
    if t1 - t0 < 1.0:
        return float('nan')
    grid = np.arange(t0, t1, 1.0 / fs)
    sa = np.interp(grid, t_a, a).std()
    sb = np.interp(grid, t_b + lag, b).std()
    return sb / sa if sa > 1e-9 else float('nan')


def align_sim_exp(sim_d, exp_d, channel='sf_up', fs=20.0, max_lag=4.0,
                  rho_gate=0.5, amp_band=(0.4, 2.5)):
    """Alinha simulação ao experimento por correlação cruzada do canal comum.
    Retorna o lag [s], ρ no pico e a razão de amplitude.

    GATE DUPLO (correção de auditoria): o alinhamento só é declarado válido se
      (i)  ρ >= rho_gate                       — há forma transiente compartilhada
      (ii) lag não encosta no teto de busca    — não é artefato do otimizador
      (iii) razão de amplitude em amp_band      — magnitudes comparáveis
    A condição (iii) é essencial: ρ é CEGO À AMPLITUDE — um modelo 5× menor/maior
    pode dar ρ≈1 com forma parecida. Sem (iii), o overlay marcava 'lag (ρ=0,99)'
    com o modelo visivelmente achatado. Falhando qualquer condição: lag=0,
    aligned=False, e o painel/tabela mostram 'sem corr.'."""
    if channel == 'sf_up':
        ta, a = exp_d['t_sf'], exp_d['sf_up']
        tb, b = sim_d['t'], sim_d['sf_up']
    else:
        ta, a = exp_d['t_att'], exp_d[channel]
        tb, b = sim_d['t'], sim_d[channel]
    lag, rho = _xcorr_lag(ta, a, tb, b, fs, max_lag)
    amp = _amp_ratio(ta, a, tb, b, lag, fs)
    at_bound = abs(abs(lag) - max_lag) < (1.5 / fs)
    amp_ok = np.isfinite(amp) and (amp_band[0] <= amp <= amp_band[1])
    aligned = (rho >= rho_gate) and (not at_bound) and amp_ok
    return {'lag_s': (lag if aligned else 0.0), 'lag_raw': lag, 'rho': rho,
            'amp_ratio': amp, 'aligned': aligned, 'channel': channel}
