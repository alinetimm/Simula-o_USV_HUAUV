"""
Overlay Comparativo: Simulação 6-DOF vs Dados Experimentais
============================================================
Script autônomo que:
  1. Roda a simulação do cenário Diagonal Anterior com GM_T
     corrigido a partir dos dados experimentais
  2. Lê o log ArduPilot (.BIN) do ensaio
  3. Gera gráficos sobrepostos (simulado vs experimental)

USO:
  python3 Overlay_SimVsExp.py

REQUISITOS:
  pip install pymavlink numpy matplotlib scipy

CONFIGURAÇÃO:
  - Ajuste LOG_PATH para o caminho do seu arquivo .BIN
  - Ajuste T_LAND_BOOT para o instante do pouso (em segundos
    desde o boot, visível no UAV Log Viewer)
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d
import os

# ══════════════════════════════════════════════════════════════════
# CONFIGURAÇÃO DO USUÁRIO — AJUSTE AQUI
# ══════════════════════════════════════════════════════════════════

# Caminho do log ArduPilot (.BIN)
LOG_PATH = '00000180.BIN'

# Instante do pouso (segundos desde boot, lido no UAV Log Viewer)
T_LAND_BOOT = 69.0

# Cenário ensaiado: posição de pouso [x, y, z] em metros
# Diagonal Anterior = [L/4, B/4, -0.2]
L, B = 1.276, 1.000
R_PAD = np.array([L/4, B/4, -0.2])

# ══════════════════════════════════════════════════════════════════
# PARÂMETROS DO MODELO — CAD ATUALIZADO + GM_T CORRIGIDO
# ══════════════════════════════════════════════════════════════════

m_usv     = 24.37837          # kg (CAD VS modelagem.SLDASM)
I_xx_cad  = 3.95093           # kg·m² (CAD)
I_yy_cad  = 2.24630           # kg·m²
I_zz_cad  = 5.86435           # kg·m²

# GM_T corrigido via ensaio de inclinação:
#   φ_exp = 5.0° para m_HUAUV=10kg em y=B/4
#   GM_T = y_pad · m_HUAUV / (m_USV · sin(φ_exp))
#        = 0.25 · 10 / (24.378 · sin(5.0°)) = 1.177 m
GM_T      = 1.177             # m  (era 0.603 — corrigido pelo ensaio)
GM_L      = 2.65              # m  (mantido — pitch exp. dentro do ruído)

diam_casco = 0.20
A_wp      = 2 * L * diam_casco
m_HUAUV   = 10.0              # kg
g         = 9.81
rho_water = 1025
R_rotor   = 0.17
k_ge_max  = 1.8
c_ge      = 1.0

# Temporização da manobra
LAND_START    = 2.0;   LAND_DUR    = 1.5
TAKEOFF_START = 10.0;  SPIKE_DUR   = 0.5;  LIFTOFF_DUR = 0.3
MAX_THR_F     = 1.4

# Perturbação ambiental (calibrada via H(jω) da baseline pré-pouso)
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
    'm_HUAUV': m_HUAUV, 'R_rotor': R_rotor,
    'k_ge_max': k_ge_max, 'c_ge': c_ge,
}

# ══════════════════════════════════════════════════════════════════
# MODELO DINÂMICO 6-DOF (idêntico ao Cenarios_Metodos_Tipos.py)
# ══════════════════════════════════════════════════════════════════

def get_tank_disturbance(t):
    if not ENABLE_TANK_DISTURBANCE:
        return np.zeros(6)
    tau = np.zeros(6)
    for dof in range(6):
        for k in range(N_WAVE_COMPONENTS):
            w = 2 * np.pi * _dist_freqs[dof, k]
            tau[dof] += (DIST_AMPLITUDES[dof] * _dist_amps[dof, k] *
                         np.sin(w * t + _dist_phases[dof, k]))
    return tau

def get_coriolis_matrix(nu, MA, params):
    m = params['m_usv']
    Ixx, Iyy, Izz = params['I_xx'], params['I_yy'], params['I_zz']
    Xu, Yv, Zw = MA[0,0], MA[1,1], MA[2,2]
    Kp, Mq, Nr = MA[3,3], MA[4,4], MA[5,5]
    u, v, w, p, q, r = nu
    CRB = np.array([
        [0,0,0, m*w, -m*v, 0], [0,0,0, -m*w, 0, m*u],
        [0,0,0, m*v, -m*u, 0],
        [-m*w, m*w, -m*v, 0, Izz*r, -Iyy*q],
        [m*v, 0, m*u, -Izz*r, 0, Ixx*p],
        [0, -m*u, 0, Iyy*q, -Ixx*p, 0]])
    CA = np.array([
        [0,0,0, Zw*w, -Yv*v, 0], [0,0,0, -Zw*w, 0, Xu*u],
        [0,0,0, Yv*v, -Xu*u, 0],
        [-Zw*w, Zw*w, -Yv*v, 0, Nr*r, -Mq*q],
        [Yv*v, 0, Xu*u, -Nr*r, 0, Kp*p],
        [0, -Xu*u, 0, Mq*q, -Kp*p, 0]])
    return CRB + CA

def get_restoring_forces(eta, params):
    gv = np.zeros(6)
    gv[2] = params['rho_water'] * params['g'] * params['A_wp'] * eta[2]
    gv[3] = params['GM_T'] * params['m_usv'] * params['g'] * np.sin(eta[3])
    gv[4] = params['GM_L'] * params['m_usv'] * params['g'] * np.sin(eta[4])
    return gv

def get_huauv_forces(t, s_usv, params):
    z_deck = s_usv[2]
    Fs = thr = 0.0
    land_end    = LAND_START + LAND_DUR
    spike_end   = TAKEOFF_START + SPIKE_DUR
    liftoff_end = spike_end + LIFTOFF_DUR
    if t < LAND_START:
        zh, thr = 1.0, m_HUAUV*g
    elif t < land_end:
        p = (t-LAND_START)/LAND_DUR; zh=1.0*(1-p); thr=m_HUAUV*g
    elif t < TAKEOFF_START:
        zh=0.0; Fs=m_HUAUV*g
    elif t < spike_end:
        p=(t-TAKEOFF_START)/SPIKE_DUR; zh=0.0
        thr=m_HUAUV*g*(1+p*(MAX_THR_F-1))
    elif t < liftoff_end:
        p=(t-spike_end)/LIFTOFF_DUR; zh=p; thr=m_HUAUV*g*MAX_THR_F
    else:
        zh=1.0; thr=m_HUAUV*g
    zr = max(zh - z_deck, 0.0)
    if thr > 0 and zr < 5*R_rotor:
        kge = 1 + (k_ge_max-1)/(1+(zr/(c_ge*R_rotor))**2)
        Fdw = kge*thr
    else:
        Fdw = 0.0
    return Fs + Fdw

def usv_dynamics(t, s, M_inv, MA, D_coeffs, params):
    eta, nu = s[:6], s[6:]
    if np.any(np.abs(nu) > 1e6) or np.any(np.abs(eta) > 1e6):
        return np.zeros(12)
    C = get_coriolis_matrix(nu, MA, params)
    Xuu,Yvv,Zw,Zww,Kp,Kpp,Mq,Mqq,Nrr,Zq = D_coeffs
    D = np.zeros((6,6))
    D[0,0]=Xuu*abs(nu[0]); D[1,1]=Yvv*abs(nu[1])
    D[2,2]=Zw+Zww*abs(nu[2]); D[3,3]=Kp+Kpp*abs(nu[3])
    D[4,4]=Mq+Mqq*abs(nu[4]); D[5,5]=Nrr*abs(nu[5])
    D[2,4]=Zq; D[4,2]=Zq
    geta = get_restoring_forces(eta, params)
    Fz = get_huauv_forces(t, s, params)
    tau = np.zeros(6)
    tau[2]=Fz; tau[3]=params['r_pad'][1]*Fz; tau[4]=-params['r_pad'][0]*Fz
    tau_env = get_tank_disturbance(t)
    nu_dot = M_inv @ (tau + tau_env - C@nu - D@nu - geta)
    phi,theta,psi = eta[3:6]
    ct=np.cos(theta); ct=ct if abs(ct)>1e-6 else 1e-6
    cp,sp=np.cos(phi),np.sin(phi)
    cps,sps=np.cos(psi),np.sin(psi); st=np.sin(theta)
    J1=np.array([[cps*ct,-sps*cp+cps*st*sp,sps*sp+cps*cp*st],
                  [sps*ct,cps*cp+sp*st*sps,-cps*sp+st*sps*cp],
                  [-st,ct*sp,ct*cp]])
    J2=np.array([[1,sp*np.tan(theta),cp*np.tan(theta)],
                  [0,cp,-sp],[0,sp/ct,cp/ct]])
    J=np.block([[J1,np.zeros((3,3))],[np.zeros((3,3)),J2]])
    return np.concatenate([J@nu, nu_dot])

# ══════════════════════════════════════════════════════════════════
# LEITURA DO LOG EXPERIMENTAL
# ══════════════════════════════════════════════════════════════════

def load_experimental(log_path, t_land_boot):
    """
    Lê arquivo .BIN ArduPilot e retorna dados de ATT e BARO
    corrigidos pelo bias pré-pouso e alinhados ao tempo da simulação.
    """
    from pymavlink import DFReader
    log = DFReader.DFReader_binary(log_path)
    att, baro = [], []
    while True:
        m = log.recv_msg()
        if m is None: break
        t = m.get_type()
        if t == 'ATT':  att.append([m.TimeUS/1e6, m.Roll, m.Pitch])
        elif t == 'BARO': baro.append([m.TimeUS/1e6, m.Alt])

    att = np.array(att);  baro = np.array(baro)
    t0  = att[0, 0]
    t_land_rel = t_land_boot - t0

    # Bias pré-pouso (média antes do evento)
    pre_att  = att[(att[:,0] - t0) < t_land_rel]
    pre_baro = baro[(baro[:,0] - t0) < t_land_rel]
    bias_roll  = pre_att[:,1].mean()
    bias_pitch = pre_att[:,2].mean()
    bias_alt   = pre_baro[:,1].mean() if len(pre_baro)>0 else 0.0

    print(f"  Log: {os.path.basename(log_path)}")
    print(f"  Duração: {att[-1,0]-t0:.1f} s | Pouso em t_rel = {t_land_rel:.1f} s")
    print(f"  Bias: Roll = {bias_roll:.2f}°, Pitch = {bias_pitch:.2f}°, Alt = {bias_alt:.3f} m")
    print(f"  Pré-pouso: {len(pre_att)} amostras ATT, {len(pre_baro)} amostras BARO")

    # Alinhar ao tempo da simulação: t_sim = (t_log - t0 - t_land_rel) + LAND_START
    return {
        'att_t':     (att[:,0] - t0 - t_land_rel) + LAND_START,
        'roll':      att[:,1] - bias_roll,
        'pitch':     att[:,2] - bias_pitch,
        'baro_t':    (baro[:,0] - t0 - t_land_rel) + LAND_START,
        'heave':     baro[:,1] - bias_alt,
        'bias_roll':  bias_roll,
        'bias_pitch': bias_pitch,
    }

# ══════════════════════════════════════════════════════════════════
# GERAÇÃO DOS GRÁFICOS DE OVERLAY
# ══════════════════════════════════════════════════════════════════

def plot_overlay(t_sim, eta_sim, exp, filename_prefix='DiagAnt'):
    """
    Gera dois gráficos de overlay:
      1. Posições angulares (Roll, Pitch) — simulado vs experimental
      2. Posição vertical (Heave) — simulado vs barômetro
    """
    C_SIM = '#2166ac'
    C_EXP = '#d62728'
    WINDOW = 25  # janela da média móvel

    plt.rcParams.update({'font.size': 11, 'font.family': 'DejaVu Sans'})

    # ── Figura 1: Roll e Pitch ───────────────────────────────────
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    fig.suptitle(
        f'Diagonal Anterior — Simulação vs Experimental\n'
        f'GM_T = {GM_T:.3f} m (corrigido via ensaio)  |  Solver: DOP853',
        fontsize=12, fontweight='bold')

    for ax, dof, label, sim_idx in zip(axes,
                                        ['roll', 'pitch'],
                                        ['Roll', 'Pitch'],
                                        [3, 4]):
        # Simulação
        ax.plot(t_sim, np.rad2deg(eta_sim[sim_idx,:]),
                color=C_SIM, lw=1.8, label=f'{label} simulado', zorder=3)

        # Experimental (bruto)
        mask = (exp['att_t'] >= t_sim[0]) & (exp['att_t'] <= t_sim[-1])
        if mask.any():
            ax.plot(exp['att_t'][mask], exp[dof][mask],
                    color=C_EXP, lw=0.4, alpha=0.4, label=f'{label} exp. (bruto)')
            # Média móvel
            if mask.sum() > WINDOW:
                smooth = uniform_filter1d(exp[dof][mask], size=WINDOW)
                ax.plot(exp['att_t'][mask], smooth,
                        color=C_EXP, lw=1.5, alpha=0.9,
                        label=f'{label} exp. (média móvel)')

        ax.axvline(LAND_START, color='gray', ls=':', lw=0.8, alpha=0.6)
        ax.axvline(LAND_START + LAND_DUR, color='gray', ls='--', lw=0.8, alpha=0.6)
        ax.axhline(0, color='k', lw=0.3, alpha=0.3)
        ax.set_ylabel(f'{label} [graus]')
        ax.legend(loc='best', fontsize=9, framealpha=0.9)
        ax.grid(True, ls=':', alpha=0.5)

    axes[-1].set_xlabel('Tempo [s]')

    # Métricas no rodapé
    sim_roll_eq  = np.rad2deg(eta_sim[3, -200:]).mean()
    sim_pitch_eq = np.rad2deg(eta_sim[4, -200:]).mean()
    mask_eq = (exp['att_t'] > 5) & (exp['att_t'] < 12)
    exp_roll_eq  = exp['roll'][mask_eq].mean() if mask_eq.any() else 0
    exp_pitch_eq = exp['pitch'][mask_eq].mean() if mask_eq.any() else 0
    fig.text(0.01, 0.01,
             f'Equilíbrio Roll:  sim = {sim_roll_eq:+.2f}°  |  exp = {exp_roll_eq:+.2f}°  |  '
             f'erro = {abs(sim_roll_eq - exp_roll_eq):.2f}°\n'
             f'Equilíbrio Pitch: sim = {sim_pitch_eq:+.2f}°  |  exp = {exp_pitch_eq:+.2f}°  |  '
             f'erro = {abs(sim_pitch_eq - exp_pitch_eq):.2f}°',
             fontsize=8, color='#444', va='bottom', style='italic', family='monospace')

    plt.tight_layout(rect=[0, 0.05, 1, 1])
    fname = f'{filename_prefix}_Angular_SimVsExp.pdf'
    plt.savefig(fname, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  -> {fname}")

    # ── Figura 2: Heave ──────────────────────────────────────────
    fig, ax = plt.subplots(1, 1, figsize=(12, 4))
    fig.suptitle(
        f'Diagonal Anterior — Heave: Simulação vs Barômetro\n'
        f'GM_T = {GM_T:.3f} m (corrigido via ensaio)  |  Solver: DOP853',
        fontsize=12, fontweight='bold')

    ax.plot(t_sim, eta_sim[2,:], color=C_SIM, lw=1.8, label='Heave simulado')
    mask_b = (exp['baro_t'] >= t_sim[0]) & (exp['baro_t'] <= t_sim[-1])
    if mask_b.any():
        ax.plot(exp['baro_t'][mask_b], exp['heave'][mask_b],
                color=C_EXP, lw=0.4, alpha=0.4, label='Heave exp. (bruto)')
        if mask_b.sum() > WINDOW:
            smooth_h = uniform_filter1d(exp['heave'][mask_b], size=WINDOW)
            ax.plot(exp['baro_t'][mask_b], smooth_h,
                    color=C_EXP, lw=1.5, alpha=0.9, label='Heave exp. (média móvel)')

    ax.axvline(LAND_START, color='gray', ls=':', lw=0.8, alpha=0.6, label='Início pouso')
    ax.axvline(LAND_START + LAND_DUR, color='gray', ls='--', lw=0.8, alpha=0.6, label='Fim pouso')
    ax.axhline(0, color='k', lw=0.3, alpha=0.3)
    ax.set_ylabel('Heave [m]')
    ax.set_xlabel('Tempo [s]')
    ax.legend(loc='best', fontsize=9, framealpha=0.9)
    ax.grid(True, ls=':', alpha=0.5)
    plt.tight_layout()
    fname = f'{filename_prefix}_Heave_SimVsExp.pdf'
    plt.savefig(fname, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  -> {fname}")

# ══════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    # ─── Montar matrizes ─────────────────────────────────────────
    MRB = np.diag([m_usv]*3 + [I_xx_cad, I_yy_cad, I_zz_cad])
    MA  = np.zeros((6, 6))
    MA[0,0]=0.05*m_usv;  MA[1,1]=0.8*m_usv;  MA[2,2]=0.8*m_usv
    MA[3,3]=0.1*I_xx_cad; MA[4,4]=0.1*I_yy_cad; MA[5,5]=0.1*I_zz_cad
    Z_qdot = -0.1 * L * m_usv
    MA[2,4] = Z_qdot;  MA[4,2] = Z_qdot
    M     = MRB + MA
    M_inv = np.linalg.inv(M)
    D_coeffs = [24.6, 172.2, 1500, 800, 300, 500, 200, 400, 0.716,
                -0.05 * m_usv * L**2]

    params = base_params.copy()
    params['r_pad'] = R_PAD

    # ─── Rodar simulação ─────────────────────────────────────────
    print("Rodando simulação Diagonal Anterior (GM_T corrigido)...")
    sol = solve_ivp(usv_dynamics, [0, 15], np.zeros(12),
                    method='DOP853', dense_output=True,
                    args=(M_inv, MA, D_coeffs, params),
                    rtol=1e-6, atol=1e-6, max_step=0.05)
    print(f"  Status: {sol.message} | nfev = {sol.nfev}")

    t_sim = np.linspace(0, 15, 1500)
    eta_sim = sol.sol(t_sim)[:6, :]

    # Equilíbrio analítico com GM_T corrigido
    phi_eq  = np.degrees(np.arcsin(R_PAD[1]*m_HUAUV/(GM_T*m_usv)))
    theta_eq = np.degrees(np.arcsin(-R_PAD[0]*m_HUAUV/(GM_L*m_usv)))
    print(f"  Equilíbrio analítico: Roll = {phi_eq:+.2f}°, Pitch = {theta_eq:+.2f}°")

    # ─── Carregar dados experimentais ────────────────────────────
    if os.path.isfile(LOG_PATH):
        print("\nCarregando dados experimentais...")
        exp = load_experimental(LOG_PATH, T_LAND_BOOT)

        print("\nGerando gráficos de overlay...")
        plot_overlay(t_sim, eta_sim, exp)
    else:
        print(f"\n  [AVISO] Log não encontrado: {LOG_PATH}")
        print(f"  Coloque o .BIN na mesma pasta do script.")
        print(f"  Gerando apenas gráfico da simulação...")

        plt.rcParams.update({'font.size': 11})
        fig, ax = plt.subplots(1, 1, figsize=(10, 5))
        ax.plot(t_sim, np.rad2deg(eta_sim[3,:]), label='Roll', lw=1.8)
        ax.plot(t_sim, np.rad2deg(eta_sim[4,:]), label='Pitch', lw=1.8)
        ax.set_xlabel('Tempo [s]'); ax.set_ylabel('Ângulo [graus]')
        ax.legend(); ax.grid(True, ls=':', alpha=0.5)
        ax.set_title(f'Simulação Diagonal Anterior (GM_T = {GM_T:.3f} m)')
        plt.tight_layout()
        plt.savefig('DiagAnt_Simulacao.pdf', dpi=300)
        plt.close()
        print("  -> DiagAnt_Simulacao.pdf")

    print("\nConcluído.")