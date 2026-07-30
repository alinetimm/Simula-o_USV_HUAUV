import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import os
import sys
import time
import csv

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, 'results')
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica

# Configuração única de massa/geometria (docs/DECISOES.md, 2026-07-28):
# m_usv=24,37837kg (com a caixa de hardware, o único KG medido), KG=0,1328.
# GM_T, GM_L, A_wp: derivados da geometria do casco via src/hydro.py.
m_usv = 24.37837
I_xx_cad, I_yy_cad, I_zz_cad = 3.95093, 2.24630, 5.86435
L, B, H = 1.27616, 1.000, 0.2993

m_HUAUV = 10.0
g = 9.81
rho_water = 1025
_hid = hidrostatica(m=m_usv, rho=rho_water, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T, GM_L, A_wp = _hid['GM_T'], _hid['GM_L'], _hid['A_wp']

# Limite de referência físico (ESTIMATIVA DE ENGENHARIA, não validada pela
# usuária — docs/CENARIOS_SEGURANCA.md): ângulo em que um dos flutuadores
# perde todo o empuxo (emerge por completo). Rotação em torno do eixo em
# t=0 (waterline central): o ponto a meia-separação/meio-comprimento sobe
# `(dim/2)*sin(ang)`; ele perde empuxo quando essa subida iguala o calado.
_S_FLUTUADORES = 0.601
ANGULO_EMERSAO_ROLL_DEG = np.degrees(np.arcsin(_hid['calado'] / (_S_FLUTUADORES / 2)))
ANGULO_EMERSAO_PITCH_DEG = np.degrees(np.arcsin(_hid['calado'] / (L / 2)))

n_rotors = 4
R_rotor = 0.17
k_ge_max = 1.8
c_ge = 1.0

LAND_START, LAND_DURATION = 2.0, 1.5
TAKEOFF_START, SPIKE_DURATION, LIFTOFF_DURATION = 10.0, 0.5, 0.3
MAX_THRUST_FACTOR = 1.4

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
    """Massa do HUAUV que o casco sustenta (contribui à rigidez restauradora)
    no instante t: m_HUAUV enquanto pousado, 0 antes do contato. Corrige
    docs/ACHADOS_AUDITORIA.md seção 12.1/13.4 (docs/DECISOES.md,
    2026-07-28) — a rigidez restauradora usava m_usv sozinho."""
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION
    return m_HUAUV if land_end <= t < liftoff_end else 0.0

def get_restoring_forces(eta, params, t):
    phi, theta, z = eta[3], eta[4], eta[2]
    g_vec = np.zeros(6)
    g_vec[2] = params['rho_water'] * params['g'] * params['A_wp'] * z
    m_total = params['m_usv'] + massa_pousada(t)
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
    
    # Limitado a >=0: evita a singularidade de k_ge em z_relative=-c_ge*R_rotor
    # (o denominador (1+ratio)**2 zera ali) — mesma correção já presente em
    # scripts/Validacao_2026.py. Bug pré-existente, não introduzido nesta fase.
    z_relative = max(z_huauv - z_deck, 0.0)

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
    
    nu_dot = M_inv @ (tau_HUAUV - C @ nu - D @ nu - g_eta)
    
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
    plt.savefig(filename, dpi=300)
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

    linhas_csv = []
    FASES = {'pouso': (0.0, 9.0), 'decolagem': (9.0, 15.0)}

    for scenario_name, pos_vector in landing_scenarios.items():
        print(f"\n>>> Simulando Cenário: {scenario_name} (Pos: {pos_vector})")
        current_params = base_params.copy(); current_params['r_pad'] = pos_vector
        current_scenario_results = {}

        display_name = scenario_display_names.get(scenario_name, scenario_name)

        for method in methods_to_compare:
            print(f"   |-- Solver: {method}", end=" ")
            start_time = time.time()
            sol = solve_ivp(usv_dynamics, t_span, s0, method=method, dense_output=True,
                            args=(M_inv, MA, D_coeffs, current_params), rtol=1e-6, atol=1e-6)
            current_scenario_results[method] = {'solution': sol, 'time_taken': time.time() - start_time}
            print(f"OK")

        print(f"   |-- Gerando gráficos...")
        safe_name = scenario_name.replace(" ", "_")
        create_comparison_plot(current_scenario_results, t_plot_land, 'linear_positions',
                             f'{display_name}: ', os.path.join(RESULTS_DIR, f'{safe_name}_LinearPos_Landing.pdf'))
        create_comparison_plot(current_scenario_results, t_plot_land, 'angular_positions',
                             f'{display_name}: ', os.path.join(RESULTS_DIR, f'{safe_name}_AngularPos_Landing.pdf'))
        create_comparison_plot(current_scenario_results, t_plot_takeoff, 'linear_positions',
                             f'{display_name}: ', os.path.join(RESULTS_DIR, f'{safe_name}_LinearPos_Takeoff.pdf'))
        create_comparison_plot(current_scenario_results, t_plot_takeoff, 'angular_positions',
                             f'{display_name}: ', os.path.join(RESULTS_DIR, f'{safe_name}_AngularPos_Takeoff.pdf'))

        # --- results/cenarios.csv: pico e equilíbrio por fase, solver DOP853 ---
        print(f"   |-- Extraindo pico/equilíbrio por fase (DOP853)...")
        sol_ref = current_scenario_results['DOP853']['solution']
        for fase_nome, (t0, t1) in FASES.items():
            t_fino = np.linspace(t0, t1, int((t1 - t0) * 10000))
            estado = sol_ref.sol(t_fino)
            roll_deg = np.degrees(estado[3])
            pitch_deg = np.degrees(estado[4])
            pico_roll = float(np.abs(roll_deg).max())
            pico_pitch = float(np.abs(pitch_deg).max())
            eq_roll = float(roll_deg[-1])
            eq_pitch = float(pitch_deg[-1])
            linhas_csv.append(dict(
                cenario=scenario_name, fase=fase_nome,
                pico_roll_deg=round(pico_roll, 4), pico_pitch_deg=round(pico_pitch, 4),
                equilibrio_roll_deg=round(eq_roll, 4), equilibrio_pitch_deg=round(eq_pitch, 4),
                limite_seguranca_roll_deg=round(ANGULO_EMERSAO_ROLL_DEG, 4),
                limite_seguranca_pitch_deg=round(ANGULO_EMERSAO_PITCH_DEG, 4),
                razao_pico_limite_roll=round(pico_roll / ANGULO_EMERSAO_ROLL_DEG, 4),
                razao_pico_limite_pitch=round(pico_pitch / ANGULO_EMERSAO_PITCH_DEG, 4),
                dentro_do_limite=(pico_roll < ANGULO_EMERSAO_ROLL_DEG) and (pico_pitch < ANGULO_EMERSAO_PITCH_DEG),
            ))

    csv_path = os.path.join(RESULTS_DIR, 'cenarios.csv')
    with open(csv_path, 'w', newline='') as f:
        cols = ['cenario', 'fase', 'pico_roll_deg', 'pico_pitch_deg',
                'equilibrio_roll_deg', 'equilibrio_pitch_deg',
                'limite_seguranca_roll_deg', 'limite_seguranca_pitch_deg',
                'razao_pico_limite_roll', 'razao_pico_limite_pitch', 'dentro_do_limite']
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(linhas_csv)
    print(f"\n -> {csv_path}  ({len(linhas_csv)} linhas)")

    print("\nProcesso concluído.")