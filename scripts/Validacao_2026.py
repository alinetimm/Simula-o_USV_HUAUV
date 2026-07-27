import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import os
import sys
import time

SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT   = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, 'results')
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica

# ═══════════════════════════════════════════════════════════════════
# PARÂMETROS ATUALIZADOS — CAD (VS modelagem.SLDASM, SolidWorks)
# ═══════════════════════════════════════════════════════════════════
# Conversão: g·mm² → kg·m² (× 1e-9)
#   Lxx = 3950931588.41 g·mm²  →  3.95093 kg·m²
#   Lyy = 2246300930.93 g·mm²  →  2.24630 kg·m²
#   Lzz = 5864349540.00 g·mm²  →  5.86435 kg·m²
#   Massa = 24378.37 g         →  24.37837 kg
# ═══════════════════════════════════════════════════════════════════

m_usv = 24.37837                                        # kg   (era 21.987)
I_xx_cad, I_yy_cad, I_zz_cad = 3.95093, 2.24630, 5.86435  # kg·m² (era 3.450, 2.124, 5.317)
L, B, H = 1.27616, 1.000, 0.2993  # L: [DESENHO], docs/ACHADOS_AUDITORIA.md seção 2
# GM_T, GM_L, A_wp: derivados da geometria do casco (docs/ACHADOS_AUDITORIA.md
# seção 3), não mais constantes digitadas. GM_T era 0.603, GM_L era 2.65,
# A_wp era 2*L*0.20 (aproximação). s, d, KG: mesmo documento seção 3.
_hid = hidrostatica(m=m_usv, rho=1025, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T = _hid['GM_T']
GM_L = _hid['GM_L']
A_wp = _hid['A_wp']

m_HUAUV = 10.0
g = 9.81
rho_water = 1025

n_rotors = 4
R_rotor = 0.17
k_ge_max = 1.8
c_ge = 1.0

LAND_START, LAND_DURATION = 2.0, 1.5
TAKEOFF_START, SPIKE_DURATION, LIFTOFF_DURATION = 10.0, 0.5, 0.3
MAX_THRUST_FACTOR = 1.4

# ═══════════════════════════════════════════════════════════════════
# MODELO DE PERTURBAÇÃO AMBIENTAL — Calibrado Experimentalmente
# ═══════════════════════════════════════════════════════════════════
# Referências:
#   [1] Fossen (2021), Cap. 8 — Environmental Forces and Moments.
#   [2] Ibrahim (2005), Liquid Sloshing Dynamics, Cambridge Univ. Press.
#   [3] Faltinsen & Timokha (2009), Sloshing, Cambridge Univ. Press.
#
# Mesmo em tanques indoor, existem perturbações residuais causadas
# por reflexões nas paredes, sloshing induzido pela colocação da
# massa, e vibrações estruturais [2,3]. Essas forças são modeladas
# como uma soma de senoides conforme o framework de [1].
#
# CALIBRAÇÃO: As amplitudes foram determinadas a partir da baseline
# pré-pouso do log 00000180.BIN (t < 69 s, 795 amostras ATT,
# 2385 amostras IMU). Para cada DOF, a amplitude 3σ da oscilação
# medida foi convertida em força/momento equivalente via:
#   - Surge/Sway: F = 3 · m · σ_acc         (2ª lei de Newton)
#   - Heave:      F = 3 · m · σ_accZ         (idem)
#   - Roll:       τ = 3 · GM_T · m · g · σ_φ (equilíbrio quase-estático)
#   - Pitch:      τ = 3 · GM_L · m · g · σ_θ (idem)
#   - Yaw:        τ = 3 · I_zz · σ_ψ̇        (momento angular)
#
# As frequências foram determinadas via FFT da baseline pré-pouso,
# com picos dominantes em Roll (0.19, 0.70, 0.95 Hz) e Pitch
# (0.13, 0.19, 0.25 Hz). A faixa [0.1, 1.0] Hz cobre todos os
# modos observados.
#
# O wrench de perturbação τ_env(t) é adicionado à equação de
# movimento: M·ν̇ + C(ν)ν + D(ν)ν + g(η) = τ_uav + τ_env
# ═══════════════════════════════════════════════════════════════════

# Habilitar/desabilitar perturbação
ENABLE_TANK_DISTURBANCE = True

# Número de componentes senoidais por DOF
N_WAVE_COMPONENTS = 8

# Amplitudes de perturbação — CALIBRADAS VIA FUNÇÃO TRANSFERÊNCIA
# Método: modelo linearizado H(jω) do sistema para cada DOF, com
# parâmetros de rigidez (GM_T, GM_L, ρgA_wp) e amortecimento (K_p,
# M_q, Z_w) extraídos do modelo 6-DOF. A amplitude A_i é calculada
# para que o RMS da resposta simulada iguale o σ da baseline
# experimental pré-pouso (00000180.BIN, t < 69 s):
#   σ_roll = 0.5627°  →  A_roll  via |H_roll(jω)|
#   σ_pitch = 1.1663° →  A_pitch via |H_pitch(jω)|
#   σ_heave ≈ 2 mm    →  A_heave via |H_heave(jω)|
# Surge, Sway e Yaw não possuem força restauradora (apenas
# amortecimento dependente de velocidade), portanto amplitudes
# mínimas são usadas para evitar drift não-físico.
# [Surge(N), Sway(N), Heave(N), Roll(N·m), Pitch(N·m), Yaw(N·m)]
DIST_AMPLITUDES = np.array([0.50, 0.50, 7.83, 4.37, 17.05, 0.05])

# Faixa de frequências — determinada via FFT da baseline pré-pouso
FREQ_MIN, FREQ_MAX = 0.1, 1.0

# Gerar frequências e fases (seed fixo = reprodutível)
_rng = np.random.RandomState(42)
_dist_freqs  = _rng.uniform(FREQ_MIN, FREQ_MAX, size=(6, N_WAVE_COMPONENTS))  # Hz
_dist_phases = _rng.uniform(0, 2*np.pi, size=(6, N_WAVE_COMPONENTS))          # rad
_dist_amps   = _rng.uniform(0.3, 1.0, size=(6, N_WAVE_COMPONENTS))            # fração da amplitude max

def get_tank_disturbance(t):
    """
    Perturbação ambiental de tanque indoor.
    Retorna vetor 6-DOF de forças/momentos [N, N, N, N·m, N·m, N·m].
    Baseado em soma de senoides com frequências de sloshing.
    """
    if not ENABLE_TANK_DISTURBANCE:
        return np.zeros(6)
    tau_env = np.zeros(6)
    for dof in range(6):
        for k in range(N_WAVE_COMPONENTS):
            omega = 2 * np.pi * _dist_freqs[dof, k]
            tau_env[dof] += (DIST_AMPLITUDES[dof] *
                             _dist_amps[dof, k] *
                             np.sin(omega * t + _dist_phases[dof, k]))
    return tau_env

base_params = {
    'm_usv': m_usv, 'I_xx': I_xx_cad, 'I_yy': I_yy_cad, 'I_zz': I_zz_cad,
    'GM_T': GM_T, 'GM_L': GM_L, 'g': g, 'rho_water': rho_water, 'A_wp': A_wp,
    'm_HUAUV': m_HUAUV, 'R_rotor': R_rotor,
    'k_ge_max': k_ge_max, 'c_ge': c_ge,
}

def get_coriolis_matrix(nu, MA, params):
    m = params['m_usv']
    Ixx, Iyy, Izz = params['I_xx'], params['I_yy'], params['I_zz']
    X_udot, Y_vdot, Z_wdot = MA[0,0], MA[1,1], MA[2,2]
    K_pdot, M_qdot, N_rdot = MA[3,3], MA[4,4], MA[5,5]
    u, v, w, p, q, r = nu
    
    CRB = np.array([
        [0, 0, 0, m*w, -m*v, 0],
        [0, 0, 0, -m*w, 0, m*u],
        [0, 0, 0, m*v, -m*u, 0],
        [-m*w, m*w, -m*v, 0, Izz*r, -Iyy*q],
        [m*v, 0, m*u, -Izz*r, 0, Ixx*p],
        [0, -m*u, 0, Iyy*q, -Ixx*p, 0]
    ])
    
    CA = np.array([
        [0, 0, 0, Z_wdot*w, -Y_vdot*v, 0],
        [0, 0, 0, -Z_wdot*w, 0, X_udot*u],
        [0, 0, 0, Y_vdot*v, -X_udot*u, 0],
        [-Z_wdot*w, Z_wdot*w, -Y_vdot*v, 0, N_rdot*r, -M_qdot*q],
        [Y_vdot*v, 0, X_udot*u, -N_rdot*r, 0, K_pdot*p],
        [0, -X_udot*u, 0, M_qdot*q, -K_pdot*p, 0]
    ])
    return CRB + CA

def massa_pousada(t):
    """Massa do HUAUV que o casco sustenta no instante t: m_HUAUV enquanto ele
    está sobre o convés (do fim do pouso ao fim da decolagem), 0 antes do
    contato. Mesma máquina de fases de get_huauv_forces — corrige
    docs/ACHADOS_AUDITORIA.md seção 12.1 (rigidez restauradora usava m_usv
    sozinho, subestimada em 41% enquanto o HUAUV está pousado)."""
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION
    return m_HUAUV if land_end <= t < liftoff_end else 0.0

def get_restoring_forces(eta, params, t):
    phi, theta, z = eta[3], eta[4], eta[2]
    g_vec = np.zeros(6)
    m_total = params['m_usv'] + massa_pousada(t)
    g_vec[2] = params['rho_water'] * params['g'] * params['A_wp'] * z
    g_vec[3] = params['GM_T'] * m_total * params['g'] * np.sin(phi)
    g_vec[4] = params['GM_L'] * m_total * params['g'] * np.sin(theta)
    return g_vec

def get_huauv_forces(t, s_usv, params):
    z_deck = s_usv[2]
    F_static, thrust = 0.0, 0.0
    
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION
    
    if t < LAND_START: 
        z_huauv = 1.0
        thrust = params['m_HUAUV'] * params['g']
    elif t < land_end: 
        progress = (t - LAND_START) / LAND_DURATION
        z_huauv = 1.0 * (1 - progress)
        thrust = params['m_HUAUV'] * params['g']
    elif t < TAKEOFF_START: 
        z_huauv = 0.0
        F_static = params['m_HUAUV'] * params['g']
        thrust = 0.0
    elif t < spike_end: 
        z_huauv = 0.0
        progress = (t - TAKEOFF_START) / SPIKE_DURATION
        thrust = params['m_HUAUV'] * params['g'] * (1 + progress * (MAX_THRUST_FACTOR - 1))
    elif t < liftoff_end: 
        progress = (t - spike_end) / LIFTOFF_DURATION
        z_huauv = 1.0 * progress
        thrust = params['m_HUAUV'] * params['g'] * MAX_THRUST_FACTOR
    else: 
        z_huauv = 1.0
        thrust = params['m_HUAUV'] * params['g']
    
    z_relative = max(z_huauv - z_deck, 0.0)  # Limitar para evitar valores negativos
    
    if thrust > 0:
        if z_relative < (5 * params['R_rotor']):
            k_ge = 1 + (params['k_ge_max'] - 1) / (1 + (z_relative / (params['c_ge'] * params['R_rotor'])))**2
            F_downwash = k_ge * thrust
        else:
            F_downwash = 0.0 
    else: 
        F_downwash = 0.0
        
    return F_static + F_downwash

def usv_dynamics(t, s, M_inv, MA, D_coeffs, params):
    eta = s[:6]
    nu = s[6:]
    
    # Proteção contra divergência numérica
    if np.any(np.abs(nu) > 1e6) or np.any(np.abs(eta) > 1e6):
        return np.zeros(12)
    
    C = get_coriolis_matrix(nu, MA, params)
    X_uu, Y_vv, Z_w, Z_ww, K_p, K_pp, M_q, M_qq, N_rr, Z_q = D_coeffs
    D = np.zeros((6,6))
    D[0,0] = X_uu * abs(nu[0])
    D[1,1] = Y_vv * abs(nu[1])
    D[2,2] = Z_w + Z_ww * abs(nu[2])
    D[3,3] = K_p + K_pp * abs(nu[3])
    D[4,4] = M_q + M_qq * abs(nu[4])
    D[5,5] = N_rr * abs(nu[5])
    D[2,4] = Z_q; D[4,2] = Z_q
    
    g_eta = get_restoring_forces(eta, params, t)
    F_HUAUV_z = get_huauv_forces(t, s, params)
    
    tau_HUAUV = np.zeros(6)
    tau_HUAUV[2] = F_HUAUV_z
    tau_HUAUV[3] = params['r_pad'][1] * F_HUAUV_z
    tau_HUAUV[4] = -params['r_pad'][0] * F_HUAUV_z
    
    # Perturbação ambiental (sloshing de tanque)
    tau_env = get_tank_disturbance(t)
    
    nu_dot = M_inv @ (tau_HUAUV + tau_env - C @ nu - D @ nu - g_eta)
    
    phi, theta, psi = eta[3:6]
    c_phi, s_phi = np.cos(phi), np.sin(phi)
    c_theta, s_theta = np.cos(theta), np.sin(theta)
    c_psi, s_psi = np.cos(psi), np.sin(psi)
    
    if abs(c_theta) < 1e-6: c_theta = 1e-6
    
    J1 = np.array([
        [c_psi*c_theta, -s_psi*c_phi+c_psi*s_theta*s_phi, s_psi*s_phi+c_psi*c_phi*s_theta],
        [s_psi*c_theta, c_psi*c_phi+s_phi*s_theta*s_psi, -c_psi*s_phi+s_theta*s_psi*c_phi],
        [-s_theta, c_theta*s_phi, c_theta*c_phi]
    ])
    J2 = np.array([[1, s_phi*np.tan(theta), c_phi*np.tan(theta)], [0, c_phi, -s_phi], [0, s_phi/c_theta, c_phi/c_theta]])
    J = np.block([[J1, np.zeros((3,3))], [np.zeros((3,3)), J2]])
    eta_dot = J @ nu
    return np.concatenate([eta_dot, nu_dot])

def create_comparison_plot(results_dict, t_eval, plot_type, title, filename):
    methods = list(results_dict.keys())
    num_methods = len(methods)
    plt.rcParams.update({'font.size': 12, 'font.family': 'arial'})
    
    fig, axes = plt.subplots(num_methods, 1, figsize=(10, 3 * num_methods), sharex=True)
    if num_methods == 1: axes = [axes]
    
    for i, method in enumerate(methods):
        ax = axes[i]
        sol = results_dict[method]['solution']
        state = sol.sol(t_eval) 
        eta, nu = state[:6, :], state[6:, :]
        
        if plot_type == 'linear_positions':
            ax.plot(t_eval, eta[0, :], label=r'Surge ($x$)', linewidth=1.5)
            ax.plot(t_eval, eta[1, :], label=r'Sway ($y$)', linewidth=1.5)
            ax.plot(t_eval, eta[2, :], label=r'Heave ($z$)', linewidth=1.5)
            ax.set_ylabel('Posição [m]')
        elif plot_type == 'angular_positions':
            ax.plot(t_eval, np.rad2deg(eta[3, :]), label=r'Roll ($\phi$)', linewidth=1.5)
            ax.plot(t_eval, np.rad2deg(eta[4, :]), label=r'Pitch ($\theta$)', linewidth=1.5)
            ax.plot(t_eval, np.rad2deg(eta[5, :]), label=r'Yaw ($\psi$)', linewidth=1.5)
            ax.set_ylabel('Ângulo [graus]')
        elif plot_type == 'linear_velocities':
            ax.plot(t_eval, nu[0, :], label=r'Vel. Surge ($u$)', linewidth=1.5)
            ax.plot(t_eval, nu[1, :], label=r'Vel. Sway ($v$)', linewidth=1.5)
            ax.plot(t_eval, nu[2, :], label=r'Vel. Heave ($w$)', linewidth=1.5)
            ax.set_ylabel('Velocidade [m/s]')
        elif plot_type == 'angular_velocities':
            ax.plot(t_eval, np.rad2deg(nu[3, :]), label=r'Vel. Roll ($p$)', linewidth=1.5)
            ax.plot(t_eval, np.rad2deg(nu[4, :]), label=r'Vel. Pitch ($q$)', linewidth=1.5)
            ax.plot(t_eval, np.rad2deg(nu[5, :]), label=r'Vel. Yaw ($r$)', linewidth=1.5)
            ax.set_ylabel('Vel. Angular [graus/s]')
        
        ax.legend(loc='best', frameon=True, fontsize=9)
        ax.grid(True, linestyle=':', alpha=0.7)
        ax.set_title(f'Solver: {method}', loc='right', fontsize=10, fontstyle='italic')
    
    axes[-1].set_xlabel('Tempo [s]')
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_DIR, filename), dpi=300)
    plt.close(fig)
    print(f" -> Salvo: {filename}")

if __name__ == "__main__":
    MRB = np.diag([m_usv, m_usv, m_usv, I_xx_cad, I_yy_cad, I_zz_cad])
    MA = np.zeros((6, 6))
    MA[0,0]=0.05*m_usv; MA[1,1]=0.8*m_usv; MA[2,2]=0.8*m_usv; MA[3,3]=0.1*I_xx_cad; MA[4,4]=0.1*I_yy_cad; MA[5,5]=0.1*I_zz_cad
    Z_qdot = -0.1*L*m_usv; MA[2,4]=Z_qdot; MA[4,2]=Z_qdot
    M = MRB + MA; M_inv = np.linalg.inv(M)
    D_coeffs = [24.6, 172.2, 1500, 800, 300, 500, 200, 400, 0.716, -0.05*m_usv*L**2]

    landing_scenarios = {
        'Nominal': np.array([0.0, 0.0, -0.2]),
        'Longitudinal_Fwd': np.array([L/4, 0.0, -0.2]),
        'Transversal_Stbd': np.array([0.0, B/4, -0.2]),
        'Diagonal_Ant': np.array([L/4, B/4, -0.2]),
        'Diagonal_Post': np.array([-L/4, -B/4, -0.2])
    }

    scenario_display_names = {
        'Nominal': 'Caso Nominal',
        'Longitudinal_Fwd': 'Excentricidade Longitudinal',
        'Transversal_Stbd': 'Excentricidade Transversal',
        'Diagonal_Ant': 'Pouso Diagonal Anterior - Acoplamento Roll-Pitch Positivo',
        'Diagonal_Post': 'Pouso Diagonal Posterior - Acoplamento Roll-Pitch Negativo'
    }
    
    methods_to_compare = ['RK23', 'RK45', 'DOP853']
    t_span = [0, 15]; s0 = np.zeros(12)
    t_plot_land = np.linspace(0, 9, 900); t_plot_takeoff = np.linspace(9, 15, 600)

    print(f"Iniciando simulações para {len(landing_scenarios)} cenários...")
    print(f"Parâmetros atualizados: m_usv = {m_usv:.3f} kg | I_xx = {I_xx_cad:.3f} | I_yy = {I_yy_cad:.3f} | I_zz = {I_zz_cad:.3f} kg·m²")
    print(f"Z_qdot = {Z_qdot:.4f} | Z_q = {D_coeffs[-1]:.4f}")
    print(f"Perturbação ambiental: {'ATIVADA' if ENABLE_TANK_DISTURBANCE else 'DESATIVADA'}"
          f" | {N_WAVE_COMPONENTS} componentes | f ∈ [{FREQ_MIN}, {FREQ_MAX}] Hz")

    for scenario_name, pos_vector in landing_scenarios.items():
        print(f"\n>>> Simulando Cenário: {scenario_name} (Pos: {pos_vector})")
        current_params = base_params.copy(); current_params['r_pad'] = pos_vector
        current_scenario_results = {}
        
        display_name = scenario_display_names.get(scenario_name, scenario_name)
        
        for method in methods_to_compare:
            print(f"   |-- Solver: {method}", end=" ")
            start_time = time.time()
            sol = solve_ivp(usv_dynamics, t_span, s0, method=method, dense_output=True,
                            args=(M_inv, MA, D_coeffs, current_params), rtol=1e-6, atol=1e-6,
                            max_step=0.05)
            current_scenario_results[method] = {'solution': sol, 'time_taken': time.time() - start_time}
            print(f"OK")

        print(f"   |-- Gerando gráficos...")
        safe_name = scenario_name.replace(" ", "_")
        create_comparison_plot(current_scenario_results, t_plot_land, 'linear_positions', 
                             f'{display_name}: ', f'{safe_name}_LinearPos_Landing.pdf')
        create_comparison_plot(current_scenario_results, t_plot_land, 'angular_positions', 
                             f'{display_name}: ', f'{safe_name}_AngularPos_Landing.pdf')
        create_comparison_plot(current_scenario_results, t_plot_takeoff, 'linear_positions', 
                             f'{display_name}: ', f'{safe_name}_LinearPos_Takeoff.pdf')
        create_comparison_plot(current_scenario_results, t_plot_takeoff, 'angular_positions', 
                             f'{display_name}: ', f'{safe_name}_AngularPos_Takeoff.pdf')

    print("\nProcesso concluído.")