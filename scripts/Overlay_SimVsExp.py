"""
Overlay Comparativo: Simulação 6-DOF vs Dados Experimentais  (v2 — auto-evento)
================================================================================
USV WhiteBoat — resposta de atitude ao pouso do HUAUV em offset lateral.

O QUE MUDOU NESTA VERSÃO (e POR QUÊ)
------------------------------------
A inspeção do log 00000180.BIN revelou três coisas que invalidavam a métrica
antiga e que esta versão trata explicitamente:

  (1) NÃO HÁ DECOLAGEM no log. O roll dá um degrau no pouso e NUNCA retorna à
      baseline. Logo não há evento de decolagem para sincronizar; a comparação
      é restrita ao transiente de POUSO. A manobra de decolagem segue na sim
      apenas para completude e é marcada como "não sincronizada" no gráfico.

  (2) A FASE POUSADA NÃO É UM PLATÔ. O roll sobe rápido para +3.21° (resposta
      hidrostática) e depois DERIVA lentamente para +3.94° ao longo de ~40 s, sem
      evento aparente. Essa deriva é quase certamente artefato de bancada
      (barco flutuando livre num tanque finito), não dinâmica do casco. Por
      isso a métrica de validação usa uma JANELA RÁPIDA logo após o degrau
      (FAST_WIN), e a deriva é apenas reportada como diagnóstico — não entra
      no número de validação.

  (3) O INSTANTE DE POUSO era lido a olho (T_LAND_BOOT chumbado). Agora é
      DETECTADO automaticamente como o degrau sustentado de maior amplitude no
      sinal de roll (detect_event), com override manual opcional. Isso remove
      o viés humano e torna o pipeline reaplicável a outros logs (Hydrone).

Demais correções herdadas da revisão anterior:
  - LOG_PATH relativo ao script (não ao CWD).
  - BARO só instância primária (I==0).
  - Coriolis pela parametrização geral de Fossen (correto p/ M não-diagonal).

LIMITAÇÕES CONHECIDAS deste ensaio (ver relatório impresso ao rodar):
  - Roll: validável só em ORDEM DE GRANDEZA. O degrau rápido (+3.21°) implica
    GM_T≈1.83 m; a deriva tardia (+3.94°) implica GM_T≈1.49 m. Nenhum dos dois
    bate com o GM_T=1.177 usado no modelo (ver docs/CIRCULARIDADE.md). A faixa
    é a incerteza honesta deste log único.
  - Pitch: resposta ao pouso fica NO PISO DE RUÍDO → inconclusivo aqui.
  - BARO inútil para heave neste regime (ruído ±0.3 m, sem degrau de calado).

USO:  python3 Overlay_SimVsExp.py   (.BIN na mesma pasta do script)
DEPS: pip install pymavlink numpy matplotlib scipy
"""

import os
import sys
import csv
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d

# ══════════════════════════════════════════════════════════════════
# CONFIGURAÇÃO
# ══════════════════════════════════════════════════════════════════
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT   = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica
from eventos import detectar_degraus
LOG_PATH    = os.path.join(REPO_ROOT, 'data', 'raw', '00000180.BIN')
RESULTS_DIR = os.path.join(REPO_ROOT, 'results')

# Instante do pouso (s desde boot):
#   None  -> detecção automática (recomendado)
#   float -> força o valor (override manual)
T_LAND_BOOT = None
# Janela de busca do evento em tempo de boot (lo, hi). Restrinja se o log tiver
# vários transientes; None = varre o log inteiro.
EVENT_SEARCH = None

# Janelas de medição RELATIVAS ao instante de pouso [s] (ver measure_step):
BASELINE_WIN = (-9.0, -1.0)   # repouso pré-pouso (longe da transição)
FAST_WIN     = ( 2.0,  7.0)   # resposta hidrostática rápida (métrica)
DRIFT_WIN    = ( 5.0, 45.0)   # deriva pós-pouso (só diagnóstico)
PITCH_NOISE_K = 1.5           # |Δpitch| < K·σ -> declara inconclusivo

# Cenário: Diagonal Anterior — pouso em [L/4, B/4, -0.2]
L, B = 1.27616, 1.000  # L: [DESENHO], docs/ACHADOS_AUDITORIA.md seção 2
R_PAD = np.array([L/4, B/4, -0.2])

# ── Parâmetros do modelo ──────────────────────────────────────────
m_usv    = 24.37837
I_xx_cad = 3.95093
I_yy_cad = 2.24630
I_zz_cad = 5.86435
# GM_T, GM_L, A_wp: derivados da geometria do casco (docs/ACHADOS_AUDITORIA.md
# seção 3), não mais constantes digitadas. GM_T era 1.177 (ajustado ao ensaio,
# ver docs/CIRCULARIDADE.md); GM_L era 2.65; A_wp era 2*L*0.20 (aproximação).
# s, d, KG: [DESENHO]/[CALCULADO], ver mesmo documento seção 3.
_hid = hidrostatica(m=m_usv, rho=1025, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T     = _hid['GM_T']
GM_L     = _hid['GM_L']
A_wp     = _hid['A_wp']
m_HUAUV  = 10.0
g        = 9.81
rho_water = 1025
R_rotor  = 0.17
k_ge_max = 1.8
c_ge     = 1.0

LAND_START    = 2.0;  LAND_DUR    = 1.5
TAKEOFF_START = 10.0; SPIKE_DUR   = 0.5;  LIFTOFF_DUR = 0.3
MAX_THR_F     = 1.4
T_END         = 15.0  # horizonte de simulação

ENABLE_TANK_DISTURBANCE = True
N_WAVE_COMPONENTS = 8
DIST_AMPLITUDES = np.array([0.50, 0.50, 7.83, 4.37, 17.05, 0.05])
FREQ_MIN, FREQ_MAX = 0.1, 1.0
_rng = np.random.RandomState(42)
_dist_freqs  = _rng.uniform(FREQ_MIN, FREQ_MAX, size=(6, N_WAVE_COMPONENTS))
_dist_phases = _rng.uniform(0, 2*np.pi, size=(6, N_WAVE_COMPONENTS))
_dist_amps   = _rng.uniform(0.3, 1.0, size=(6, N_WAVE_COMPONENTS))

base_params = {
    'm_usv': m_usv, 'I_xx': I_xx_cad, 'I_yy': I_yy_cad, 'I_zz': I_zz_cad,
    'GM_T': GM_T, 'GM_L': GM_L, 'g': g, 'rho_water': rho_water, 'A_wp': A_wp,
    'm_HUAUV': m_HUAUV, 'R_rotor': R_rotor, 'k_ge_max': k_ge_max, 'c_ge': c_ge,
}

# ══════════════════════════════════════════════════════════════════
# MODELO 6-DOF
# ══════════════════════════════════════════════════════════════════
def get_tank_disturbance(t):
    if not ENABLE_TANK_DISTURBANCE:
        return np.zeros(6)
    tau = np.zeros(6)
    for dof in range(6):
        for k in range(N_WAVE_COMPONENTS):
            w = 2*np.pi*_dist_freqs[dof, k]
            tau[dof] += (DIST_AMPLITUDES[dof]*_dist_amps[dof, k] *
                         np.sin(w*t + _dist_phases[dof, k]))
    return tau

def _skew(a):
    return np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])

def get_coriolis_matrix(nu, M, params):
    """Coriolis pela parametrização geral de Fossen (2011) a partir de M
    completo: C(nu)=[[0,-S(M11 v1+M12 v2)],[-S(M11 v1+M12 v2),-S(M21 v1+M22 v2)]].
    Anti-simétrica por construção e válida com massa adicionada fora da diagonal."""
    v1, v2 = nu[:3], nu[3:]
    top = M[:3, :3] @ v1 + M[:3, 3:] @ v2
    bot = M[3:, :3] @ v1 + M[3:, 3:] @ v2
    C = np.zeros((6, 6))
    C[:3, 3:] = -_skew(top); C[3:, :3] = -_skew(top); C[3:, 3:] = -_skew(bot)
    return C

def massa_pousada(t):
    """Massa do HUAUV que o casco sustenta (contribui ao deslocamento e à
    rigidez restauradora) no instante t: m_HUAUV enquanto ele está sobre o
    convés (do fim do pouso ao fim da decolagem), 0 antes do contato.
    Mesma máquina de fases de get_huauv_forces — corrige
    docs/ACHADOS_AUDITORIA.md seção 12.1 (a rigidez restauradora usava
    m_usv sozinho, subestimando-a em 41% enquanto o HUAUV está pousado)."""
    land_end = LAND_START + LAND_DUR
    spike_end = TAKEOFF_START + SPIKE_DUR
    liftoff_end = spike_end + LIFTOFF_DUR
    return m_HUAUV if land_end <= t < liftoff_end else 0.0

def get_restoring_forces(eta, params, t):
    gv = np.zeros(6)
    m_total = params['m_usv'] + massa_pousada(t)
    gv[2] = params['rho_water']*params['g']*params['A_wp']*eta[2]
    gv[3] = params['GM_T']*m_total*params['g']*np.sin(eta[3])
    gv[4] = params['GM_L']*m_total*params['g']*np.sin(eta[4])
    return gv

def get_huauv_forces(t, s_usv, params):
    z_deck = s_usv[2]; Fs = thr = 0.0
    land_end = LAND_START + LAND_DUR
    spike_end = TAKEOFF_START + SPIKE_DUR
    liftoff_end = spike_end + LIFTOFF_DUR
    if t < LAND_START:      zh, thr = 1.0, m_HUAUV*g
    elif t < land_end:      p=(t-LAND_START)/LAND_DUR; zh=1.0*(1-p); thr=m_HUAUV*g
    elif t < TAKEOFF_START:  zh=0.0; Fs=m_HUAUV*g
    elif t < spike_end:      p=(t-TAKEOFF_START)/SPIKE_DUR; zh=0.0; thr=m_HUAUV*g*(1+p*(MAX_THR_F-1))
    elif t < liftoff_end:    p=(t-spike_end)/LIFTOFF_DUR; zh=p; thr=m_HUAUV*g*MAX_THR_F
    else:                    zh=1.0; thr=m_HUAUV*g
    zr = max(zh - z_deck, 0.0)
    if thr > 0 and zr < 5*R_rotor:
        kge = 1 + (k_ge_max-1)/(1+(zr/(c_ge*R_rotor))**2); Fdw = kge*thr
    else:
        Fdw = 0.0
    return Fs + Fdw

def usv_dynamics(t, s, M_inv, M, D_coeffs, params):
    eta, nu = s[:6], s[6:]
    if np.any(np.abs(nu) > 1e6) or np.any(np.abs(eta) > 1e6):
        return np.zeros(12)
    C = get_coriolis_matrix(nu, M, params)
    Xuu,Yvv,Zw,Zww,Kp,Kpp,Mq,Mqq,Nrr,Zq = D_coeffs
    D = np.zeros((6,6))
    D[0,0]=Xuu*abs(nu[0]); D[1,1]=Yvv*abs(nu[1]); D[2,2]=Zw+Zww*abs(nu[2])
    D[3,3]=Kp+Kpp*abs(nu[3]); D[4,4]=Mq+Mqq*abs(nu[4]); D[5,5]=Nrr*abs(nu[5])
    D[2,4]=Zq; D[4,2]=Zq
    geta = get_restoring_forces(eta, params, t)
    Fz = get_huauv_forces(t, s, params)
    tau = np.zeros(6)
    tau[2]=Fz; tau[3]=params['r_pad'][1]*Fz; tau[4]=-params['r_pad'][0]*Fz
    tau_env = get_tank_disturbance(t)
    nu_dot = M_inv @ (tau + tau_env - C@nu - D@nu - geta)
    phi,theta,psi = eta[3:6]
    ct=np.cos(theta); ct=ct if abs(ct)>1e-6 else 1e-6
    cp,sp=np.cos(phi),np.sin(phi); cps,sps=np.cos(psi),np.sin(psi); st=np.sin(theta)
    J1=np.array([[cps*ct,-sps*cp+cps*st*sp,sps*sp+cps*cp*st],
                 [sps*ct,cps*cp+sp*st*sps,-cps*sp+st*sps*cp],[-st,ct*sp,ct*cp]])
    J2=np.array([[1,sp*np.tan(theta),cp*np.tan(theta)],[0,cp,-sp],[0,sp/ct,cp/ct]])
    J=np.block([[J1,np.zeros((3,3))],[np.zeros((3,3)),J2]])
    return np.concatenate([J@nu, nu_dot])

# ══════════════════════════════════════════════════════════════════
# DETECÇÃO DE EVENTO E MEDIÇÃO DE DEGRAU (núcleo da v2)
# ══════════════════════════════════════════════════════════════════
def detect_event(t, sig, search=None, pre=8.0, post=5.0, gap=1.0, smooth=25,
                 min_amp=1.0, min_sep=25.0):
    """Detecta o instante de um DEGRAU SUSTENTADO no sinal (ex.: o jogo do
    casco quando o HUAUV pousa em offset lateral). Substitui a leitura manual
    de T_LAND_BOOT.

    CORRIGIDO (docs/ACHADOS_AUDITORIA.md seção 6, docs/DECISOES.md): a versão
    anterior retornava o degrau de MAIOR amplitude do log inteiro — um viés de
    seleção que, em 00000180.BIN, coincide com o evento mais anômalo (ver
    seção 10 do mesmo documento), descartando os quatro eventos mais
    representativos. Esta versão delega a `eventos.detectar_degraus`
    (`src/eventos.py`), que retorna TODOS os degraus sustentados >= `min_amp`
    separados por >= `min_sep`, e devolve o PRIMEIRO evento no tempo (não o
    maior) — o critério de seleção mudou de "amplitude máxima" para
    "cronologicamente primeiro evento sustentado". Para consumir todos os
    eventos de um log (não só o primeiro), chamar `detectar_degraus`
    diretamente — é o que `results/gerar_tabela_validacao.py` faz.

    Parameters
    ----------
    t, sig : arrays em tempo de boot.
    search : (lo, hi) p/ restringir a busca; None = log inteiro.
    pre, post, gap : larguras das janelas e folga, em segundos.
    smooth : tamanho da média móvel de pré-suavização (amostras).
    min_amp : amplitude mínima do degrau [mesma unidade de sig] (default 1.0).
    min_sep : separação temporal mínima entre eventos distintos [s] (default 25.0).

    Returns
    -------
    (t_event, delta_detectado) — o primeiro evento cronologicamente.
    """
    eventos = detectar_degraus(t, sig, min_amp=min_amp, min_sep=min_sep,
                               pre=pre, post=post, gap=gap, smooth=smooth,
                               search=search)
    if not eventos:
        raise RuntimeError("detect_event: nenhum candidato válido (ajuste search/pre/post/min_amp).")
    return eventos[0]

def measure_step(t, sig, te, baseline, fast, drift):
    """Mede o degrau de 'sig' no evento 'te' com REJEIÇÃO DE DERIVA.

    Retorna o degrau RÁPIDO (resposta hidrostática logo após o evento, métrica
    de validação) e, separadamente, a INCLINAÇÃO da deriva pós-evento e o nível
    tardio — que aqui são apenas DIAGNÓSTICO de artefato de bancada e NÃO entram
    na métrica. Janelas são relativas a 'te' em segundos.
    """
    def win(a, b):
        m = (t >= te+a) & (t < te+b)
        return (sig[m].mean(), sig[m].std(), int(m.sum())) if m.any() else (np.nan, np.nan, 0)
    b_mean, b_std, _ = win(*baseline)
    f_mean, f_std, nf = win(*fast)
    md = (t >= te+drift[0]) & (t < te+drift[1])
    slope = np.polyfit(t[md]-te, sig[md], 1)[0] if md.sum() > 10 else np.nan
    late  = sig[md].mean() - b_mean if md.sum() else np.nan
    return dict(base=b_mean, base_std=b_std, step=f_mean-b_mean,
                step_std=f_std, n_fast=nf, drift_slope=slope, late=late)

def implied_GM_T(dphi_deg):
    """GM_T que o MODELO precisaria para reproduzir um degrau de roll dphi_deg,
    com o HUAUV pousado: GM_T·(m_usv+m_HUAUV)·sin(φ)=y·m_HUAUV (mesma convenção
    de src/predicao.py — corrigido de m_usv sozinho, docs/ACHADOS_AUDITORIA.md
    seção 12.1)."""
    return (m_HUAUV*R_PAD[1]) / ((m_usv+m_HUAUV)*np.sin(np.radians(dphi_deg)))

# ══════════════════════════════════════════════════════════════════
# LOG EXPERIMENTAL
# ══════════════════════════════════════════════════════════════════
def load_experimental(log_path):
    """Lê o .BIN, detecta o pouso (ou usa override), mede os degraus de roll e
    pitch com rejeição de deriva, remove o bias de repouso e alinha ao tempo da
    simulação (pouso -> LAND_START). Retorna dados alinhados + relatório."""
    from pymavlink import DFReader
    log = DFReader.DFReader_binary(log_path)
    att, baro = [], []
    while True:
        m = log.recv_msg()
        if m is None: break
        ty = m.get_type()
        if ty == 'ATT':
            att.append([m.TimeUS/1e6, m.Roll, m.Pitch])
        elif ty == 'BARO' and m.I == 0:
            baro.append([m.TimeUS/1e6, m.Alt])
    att = np.array(att); baro = np.array(baro)
    tb = att[:, 0]

    # --- 1) instante de pouso: auto ou override ---
    if T_LAND_BOOT is None:
        t_land, det = detect_event(tb, att[:, 1], search=EVENT_SEARCH)
        src = f"auto (Δroll_det={det:+.2f}°)"
    else:
        t_land, src = float(T_LAND_BOOT), "override manual"

    # --- 2) degraus com rejeição de deriva ---
    mr = measure_step(tb, att[:, 1], t_land, BASELINE_WIN, FAST_WIN, DRIFT_WIN)
    mp = measure_step(tb, att[:, 2], t_land, BASELINE_WIN, FAST_WIN, DRIFT_WIN)

    # --- 3) bias = nível de repouso na janela baseline ---
    bias_roll, bias_pitch = mr['base'], mp['base']
    mbias_b = (baro[:, 0] >= t_land+BASELINE_WIN[0]) & (baro[:, 0] < t_land+BASELINE_WIN[1])
    bias_alt = baro[mbias_b, 1].mean() if mbias_b.any() else 0.0

    # --- 4) alinhamento ao tempo da simulação (pouso -> LAND_START) ---
    shift = lambda x: (x - t_land) + LAND_START
    exp = {
        'att_t':  shift(att[:, 0]), 'roll': att[:, 1]-bias_roll, 'pitch': att[:, 2]-bias_pitch,
        'baro_t': shift(baro[:, 0]), 'heave': baro[:, 1]-bias_alt,
        't_land_boot': t_land, 'src': src, 'mr': mr, 'mp': mp,
    }
    return exp

def print_report(exp, sim_roll_fast, sim_pitch_fast):
    """Relatório de validação focado no degrau rápido, com a ambiguidade
    fast-vs-deriva explícita e o status de cada DOF."""
    mr, mp = exp['mr'], exp['mp']
    print("\n── RELATÓRIO DE VALIDAÇÃO (degrau de pouso) ──────────────")
    print(f"  Pouso (boot): {exp['t_land_boot']:.1f} s  [{exp['src']}]")
    print(f"  Bias removido: Roll={mr['base']:+.2f}°  Pitch={mp['base']:+.2f}°")
    print(f"\n  ROLL")
    print(f"    degrau rápido  exp = {mr['step']:+.2f}° ± {mr['step_std']:.2f}  "
          f"(janela {FAST_WIN} s, n={mr['n_fast']})")
    print(f"    degrau rápido  sim = {sim_roll_fast:+.2f}°   ->  erro = "
          f"{abs(sim_roll_fast-mr['step']):.2f}°")
    print(f"    GM_T implícito p/ casar o exp = {implied_GM_T(mr['step']):.2f} m  "
          f"(modelo usa {GM_T:.3f} m)")
    if not np.isnan(mr['drift_slope']) and abs(mr['drift_slope']) > 0.01:
        print(f"    [!] DERIVA pós-pouso = {mr['drift_slope']*1e3:+.1f} m°/s "
              f"(nível tardio {mr['late']:+.2f}°). Fase pousada NÃO é platô — "
              f"provável artefato de barco não restrito; deriva ignorada na métrica.")
    print(f"\n  PITCH")
    inconclusive = abs(mp['step']) < PITCH_NOISE_K*mp['base_std']
    print(f"    degrau rápido  exp = {mp['step']:+.2f}° ± {mp['step_std']:.2f}  "
          f"(ruído baseline σ={mp['base_std']:.2f})")
    print(f"    degrau rápido  sim = {sim_pitch_fast:+.2f}°")
    print(f"    status: {'INCONCLUSIVO (resposta < K·σ ruído)' if inconclusive else 'mensurável'}")
    print("──────────────────────────────────────────────────────────")

def write_metrics_csv(exp, sim_roll_fast, sim_pitch_fast, eq_roll, eq_pitch, path):
    """Grava em CSV as métricas do relatório de validação. Nenhum valor é recalculado
    aqui: todos vêm dos mesmos dicts/variáveis que print_report já usa para imprimir —
    ver RASTREABILIDADE.md seção 1 para a origem de cada um."""
    mr, mp = exp['mr'], exp['mp']
    inconclusive = abs(mp['step']) < PITCH_NOISE_K*mp['base_std']
    rows = [
        ('pouso_boot_detectado', f"{exp['t_land_boot']:.1f}", 's', 'print_report'),
        ('roll_degrau_rapido_exp', f"{mr['step']:.2f}", 'graus', 'measure_step (FAST_WIN)'),
        ('roll_degrau_rapido_sim', f"{sim_roll_fast:.2f}", 'graus', '__main__ (sim_roll_fast)'),
        ('roll_erro_abs', f"{abs(sim_roll_fast-mr['step']):.2f}", 'graus', 'print_report'),
        ('roll_GM_T_implicito_exp', f"{implied_GM_T(mr['step']):.2f}", 'm', 'implied_GM_T'),
        ('GM_T_modelo_usado', f"{GM_T:.3f}", 'm', 'constante do script'),
        ('roll_deriva_pos_pouso_slope', f"{mr['drift_slope']*1e3:.1f}", 'm-grau/s (x1e3)', 'measure_step (DRIFT_WIN)'),
        ('roll_nivel_tardio', f"{mr['late']:.2f}", 'graus', 'measure_step (DRIFT_WIN)'),
        ('pitch_degrau_rapido_exp', f"{mp['step']:.2f}", 'graus', 'measure_step (FAST_WIN)'),
        ('pitch_degrau_rapido_sim', f"{sim_pitch_fast:.2f}", 'graus', '__main__ (sim_pitch_fast)'),
        ('pitch_status', 'INCONCLUSIVO' if inconclusive else 'mensuravel', '-', 'print_report'),
        ('equilibrio_analitico_roll', f"{eq_roll:.2f}", 'graus', '__main__ (fórmula fechada)'),
        ('equilibrio_analitico_pitch', f"{eq_pitch:.2f}", 'graus', '__main__ (fórmula fechada)'),
    ]
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['metric', 'valor', 'unidade', 'fonte'])
        w.writerows(rows)
    print(f"  -> {path}")

# ══════════════════════════════════════════════════════════════════
# OVERLAY
# ══════════════════════════════════════════════════════════════════
def plot_overlay(t_sim, eta_sim, exp, prefix='DiagAnt'):
    C_SIM, C_EXP, WIN = '#2166ac', '#d62728', 25
    fw = (LAND_START+FAST_WIN[0], LAND_START+FAST_WIN[1])  # janela rápida no tempo da sim
    plt.rcParams.update({'font.size': 11, 'font.family': 'DejaVu Sans'})

    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    fig.suptitle(f'Diagonal Anterior — Sim vs Exp  |  GM_T={GM_T:.3f} m  |  DOP853',
                 fontsize=12, fontweight='bold')
    for ax, dof, lab, idx in zip(axes, ['roll','pitch'], ['Roll','Pitch'], [3,4]):
        ax.plot(t_sim, np.rad2deg(eta_sim[idx]), color=C_SIM, lw=1.8,
                label=f'{lab} simulado', zorder=3)
        mask = (exp['att_t'] >= t_sim[0]) & (exp['att_t'] <= t_sim[-1])
        if mask.any():
            ax.plot(exp['att_t'][mask], exp[dof][mask], color=C_EXP, lw=0.4,
                    alpha=0.35, label=f'{lab} exp. (bruto)')
            if mask.sum() > WIN:
                ax.plot(exp['att_t'][mask], uniform_filter1d(exp[dof][mask], WIN),
                        color=C_EXP, lw=1.5, alpha=0.9, label=f'{lab} exp. (média)')
        ax.axvspan(*fw, color='green', alpha=0.08, label='janela rápida (métrica)')
        ax.axvline(LAND_START, color='gray', ls=':', lw=0.8, alpha=0.6)
        ax.axvline(TAKEOFF_START, color='orange', ls='-.', lw=0.8, alpha=0.6)
        ax.axhline(0, color='k', lw=0.3, alpha=0.3)
        ax.set_ylabel(f'{lab} [graus]')
        ax.legend(loc='best', fontsize=8, framealpha=0.9)
        ax.grid(True, ls=':', alpha=0.5)
    axes[-1].set_xlabel('Tempo [s]   (t > linha laranja: decolagem NÃO presente/sincronizada no log)')

    mr, mp = exp['mr'], exp['mp']
    sr = np.rad2deg(eta_sim[3])[(t_sim>=fw[0])&(t_sim<fw[1])].mean()
    sp = np.rad2deg(eta_sim[4])[(t_sim>=fw[0])&(t_sim<fw[1])].mean()
    fig.text(0.01, 0.01,
             f'Degrau rápido [janela {FAST_WIN}s]  '
             f'Roll: sim={sr:+.2f}° exp={mr["step"]:+.2f}° (err {abs(sr-mr["step"]):.2f}°)  |  '
             f'Pitch: sim={sp:+.2f}° exp={mp["step"]:+.2f}° (σ_ruído={mp["base_std"]:.2f}°)  |  '
             f'GM_T_implícito(roll)={implied_GM_T(mr["step"]):.2f} m',
             fontsize=8, color='#444', va='bottom', style='italic', family='monospace')
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    fname = os.path.join(RESULTS_DIR, f'{prefix}_Angular_SimVsExp.pdf')
    plt.savefig(fname, dpi=300, bbox_inches='tight'); plt.close()
    print(f"  -> {fname}")

# ══════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    MRB = np.diag([m_usv]*3 + [I_xx_cad, I_yy_cad, I_zz_cad])
    MA  = np.zeros((6,6))
    MA[0,0]=0.05*m_usv; MA[1,1]=0.8*m_usv; MA[2,2]=0.8*m_usv
    MA[3,3]=0.1*I_xx_cad; MA[4,4]=0.1*I_yy_cad; MA[5,5]=0.1*I_zz_cad
    Z_qdot=-0.1*L*m_usv; MA[2,4]=Z_qdot; MA[4,2]=Z_qdot
    M = MRB + MA; M_inv = np.linalg.inv(M)
    D_coeffs = [24.6,172.2,1500,800,300,500,200,400,0.716,-0.05*m_usv*L**2]
    params = base_params.copy(); params['r_pad'] = R_PAD

    print("Rodando simulação Diagonal Anterior...")
    sol = solve_ivp(usv_dynamics, [0, T_END], np.zeros(12), method='DOP853',
                    dense_output=True, args=(M_inv, M, D_coeffs, params),
                    rtol=1e-6, atol=1e-6, max_step=0.05)
    print(f"  Status: {sol.message} | nfev={sol.nfev}")
    t_sim = np.linspace(0, T_END, int(T_END*100)); eta_sim = sol.sol(t_sim)[:6, :]

    # valores da sim na MESMA janela rápida usada no exp
    fw = (LAND_START+FAST_WIN[0], LAND_START+FAST_WIN[1])
    mfw = (t_sim >= fw[0]) & (t_sim < fw[1])
    sim_roll_fast  = np.rad2deg(eta_sim[3])[mfw].mean()
    sim_pitch_fast = np.rad2deg(eta_sim[4])[mfw].mean()
    # Equilíbrio com o HUAUV pousado: usa a massa total (m_usv+m_HUAUV), não m_usv
    # sozinho — mesma correção de get_restoring_forces/implied_GM_T, ver
    # docs/ACHADOS_AUDITORIA.md seção 12.1. Deve bater com src/predicao.py.
    eq_roll  = np.degrees(np.arcsin(R_PAD[1]*m_HUAUV/(GM_T*(m_usv+m_HUAUV))))
    eq_pitch = np.degrees(np.arcsin(-R_PAD[0]*m_HUAUV/(GM_L*(m_usv+m_HUAUV))))
    print(f"  Equilíbrio analítico (pousado): Roll={eq_roll:+.2f}°, Pitch={eq_pitch:+.2f}°")

    if os.path.isfile(LOG_PATH):
        print("\nCarregando dados experimentais...")
        exp = load_experimental(LOG_PATH)
        print_report(exp, sim_roll_fast, sim_pitch_fast)
        write_metrics_csv(exp, sim_roll_fast, sim_pitch_fast, eq_roll, eq_pitch,
                          os.path.join(RESULTS_DIR, 'metrics_overlay.csv'))
        print("\nGerando overlay...")
        plot_overlay(t_sim, eta_sim, exp)
    else:
        print(f"\n  [AVISO] Log não encontrado: {LOG_PATH}")
        fig, ax = plt.subplots(figsize=(10,5))
        ax.plot(t_sim, np.rad2deg(eta_sim[3]), label='Roll', lw=1.8)
        ax.plot(t_sim, np.rad2deg(eta_sim[4]), label='Pitch', lw=1.8)
        ax.set_xlabel('Tempo [s]'); ax.set_ylabel('Ângulo [graus]')
        ax.legend(); ax.grid(True, ls=':', alpha=0.5)
        out = os.path.join(RESULTS_DIR, 'DiagAnt_Simulacao.pdf')
        plt.tight_layout(); plt.savefig(out, dpi=300); plt.close()
        print(f"  -> {out}")
    print("\nConcluído.")