import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import matplotlib.patches as patches

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica

# Configuração única de massa/geometria (docs/DECISOES.md, 2026-07-28):
# m_usv=24,37837kg (com a caixa de hardware, o único KG medido), KG=0,1328.
# GM_T, GM_L, A_wp: derivados da geometria do casco via src/hydro.py.
m_usv = 24.37837
I_xx_cad, I_yy_cad, I_zz_cad = 3.95093, 2.24630, 5.86435
L, B, H = 1.27616, 1.000, 0.2993

X_uu = 24.6
Y_vv = 172.2
N_rr = 0.716
Z_w_damping, Z_ww = 1500, 800
K_p, K_pp = 300, 500
M_q, M_qq = 200, 400


m_HUAUV = 10.0
r_pad = np.array([L / 4, B / 4, -0.2])
g = 9.81
rho_water = 1025
rho_air = 1.225


n_rotors = 4
R_rotor = 0.17
A_disk = n_rotors * np.pi * R_rotor**2
k_ge_max = 1.8
c_ge = 1.0

_hid = hidrostatica(m=m_usv, rho=rho_water, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T, GM_L, A_wp = _hid['GM_T'], _hid['GM_L'], _hid['A_wp']

MRB = np.diag([m_usv, m_usv, m_usv, I_xx_cad, I_yy_cad, I_zz_cad])
MA = np.zeros((6, 6))
MA[0,0] = 0.05 * m_usv
MA[1,1] = 0.8 * m_usv
MA[2,2] = 0.8 * m_usv
MA[3,3] = 0.1 * I_xx_cad
MA[4,4] = 0.1 * I_yy_cad
MA[5,5] = 0.1 * I_zz_cad
Z_qdot = -0.1 * m_usv * L
MA[2,4] = Z_qdot
MA[4,2] = Z_qdot
M = MRB + MA
M_inv = np.linalg.inv(M)

def get_coriolis_matrix(nu):
    """Calcula a matriz de Coriolis e centrípeta C(nu) = CRB(nu) + CA(nu)."""
    m = m_usv
    Ixx, Iyy, Izz = I_xx_cad, I_yy_cad, I_zz_cad
    
    X_udot, Y_vdot, Z_wdot = MA[0,0], MA[1,1], MA[2,2]
    K_pdot, M_qdot, N_rdot = MA[3,3], MA[4,4], MA[5,5]
    
    u, v, w, p, q, r = nu
    
    # Matriz de Corpo Rígido CRB(nu)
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


LAND_START = 2.0
LAND_DURATION = 1.5
TAKEOFF_START = 10.0
SPIKE_DURATION = 0.5
LIFTOFF_DURATION = 0.3
MAX_THRUST_FACTOR = 1.4

def massa_pousada(t):
    """Massa do HUAUV que o casco sustenta (contribui à rigidez restauradora)
    no instante t: m_HUAUV enquanto pousado, 0 antes do contato. Corrige
    docs/ACHADOS_AUDITORIA.md seção 12.1/13.4 (docs/DECISOES.md,
    2026-07-28) — a rigidez restauradora usava m_usv sozinho."""
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION
    return m_HUAUV if land_end <= t < liftoff_end else 0.0

def get_restoring_forces(eta, t):
    """Calcula as forças restauradoras hidrostáticas."""
    phi, theta, z = eta[3], eta[4], eta[2]
    g_vec = np.zeros(6)
    g_vec[2] = rho_water * g * A_wp * z
    m_total = m_usv + massa_pousada(t)
    g_vec[3] = GM_T * (m_total * g) * np.sin(phi)
    g_vec[4] = GM_L * (m_total * g) * np.sin(theta)
    return g_vec

def get_ground_effect_coeff(z_rel, R):
    """Calcula o coeficiente de amplificação do Efeito Solo (k_ge)."""
    if z_rel <= 0:
        return k_ge_max
    k_ge = 1 + (k_ge_max - 1) / (1 + (z_rel / (c_ge * R)))**2
    return k_ge

def get_huauv_forces(t, s_usv):
    """Modela a força vertical total (Peso + Downwash) do HUAUV no USV."""
    z_deck = s_usv[2] 
    F_static = 0.0
    thrust = 0.0

    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION

    if t < LAND_START:
        z_huauv = 1.0 
        thrust = m_HUAUV * g
    elif t < land_end:
        progress = (t - LAND_START) / LAND_DURATION
        z_huauv = 1.0 * (1 - progress) 
        thrust = m_HUAUV * g
    elif t < TAKEOFF_START:
        z_huauv = 0.0
        F_static = m_HUAUV * g
        thrust = 0.0 
    elif t < spike_end:
        z_huauv = 0.0
        progress = (t - TAKEOFF_START) / SPIKE_DURATION
        thrust = m_HUAUV * g * (1 + progress * (MAX_THRUST_FACTOR - 1))
    elif t < liftoff_end:
        progress = (t - spike_end) / LIFTOFF_DURATION
        z_huauv = 1.0 * progress # Subida linear
        thrust = m_HUAUV * g * MAX_THRUST_FACTOR 
    else:
        z_huauv = 1.0
        thrust = m_HUAUV * g 
    z_relative = z_huauv - z_deck
    
    if thrust > 0 and z_relative < (5 * R_rotor):
        k_ge = get_ground_effect_coeff(z_relative, R_rotor)
        F_downwash = k_ge * thrust
    elif thrust > 0: 
        F_downwash = thrust 
    else:
        F_downwash = 0.0

    return F_static + F_downwash

def usv_dynamics(t, s):
    """Função principal da dinâmica do USV para o solver ODE."""
    eta, nu = s[:6], s[6:]
    

    C = get_coriolis_matrix(nu)
    
    D = np.zeros((6,6))
    D[0,0] = X_uu * abs(nu[0])
    D[1,1] = Y_vv * abs(nu[1])
    D[2,2] = Z_w_damping + Z_ww * abs(nu[2])
    D[3,3] = K_p + K_pp * abs(nu[3])
    D[4,4] = M_q + M_qq * abs(nu[4])
    D[5,5] = N_rr * abs(nu[5])
    Z_q = -0.05 * m_usv * L**2
    D[2,4] = Z_q
    D[4,2] = Z_q
    

    g_eta = get_restoring_forces(eta, t)
    F_HUAUV_z = get_huauv_forces(t, s) 
    
    tau_HUAUV = np.zeros(6)
    tau_HUAUV[2] = F_HUAUV_z
    tau_HUAUV[3] = r_pad[1] * F_HUAUV_z
    tau_HUAUV[4] = -r_pad[0] * F_HUAUV_z
    
    nu_dot = M_inv @ (tau_HUAUV - C @ nu - D @ nu - g_eta)
    
    phi, theta, psi = eta[3:6]
    c_phi, s_phi = np.cos(phi), np.sin(phi)
    c_theta, s_theta = np.cos(theta), np.sin(theta)
    c_psi, s_psi = np.cos(psi), np.sin(psi)
    
    J1 = np.array([
        [c_psi*c_theta, -s_psi*c_phi+c_psi*s_theta*s_phi,  s_psi*s_phi+c_psi*c_phi*s_theta],
        [s_psi*c_theta,  c_psi*c_phi+s_phi*s_theta*s_psi, -c_psi*s_phi+s_theta*s_psi*c_phi],
        [-s_theta,       c_theta*s_phi,                   c_theta*c_phi]
    ])
    
    if abs(c_theta) < 1e-6: c_theta = 1e-6 
    
    J2 = np.array([
        [1, s_phi*np.tan(theta), c_phi*np.tan(theta)],
        [0, c_phi,              -s_phi],
        [0, s_phi/c_theta,       c_phi/c_theta]
    ])
    
    J = np.block([[J1, np.zeros((3,3))], [np.zeros((3,3)), J2]])
    eta_dot = J @ nu
    
    return np.concatenate([eta_dot, nu_dot])


def plot_linear_positions(t_eval, sol_dense, scenario_name):
    """Plota as posições lineares em um gráfico individual."""
    plt.rcParams.update({'font.size': 18})
    sol_points = sol_dense.sol(t_eval)
    eta = sol_points[:6, :]
    
    force_vals = [get_huauv_forces(t, sol_points[:, i]) for i, t in enumerate(t_eval)]

    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(t_eval, eta[0, :], label='Surge (x)')
    ax.plot(t_eval, eta[1, :], label='Sway (y)')
    ax.plot(t_eval, eta[2, :], label='Heave (z)')
    ax.set_ylabel('Posição Linear (m)')
    ax.set_title(f'Posições Lineares no Ref. Inercial - {scenario_name}')
    ax.set_xlabel('Tempo (s)')
    ax.grid(True)

    ax_force = ax.twinx()
    ax_force.plot(t_eval, force_vals, 'k--', alpha=0.5, label='Força do HUAUV (N)')
    ax_force.set_ylabel('Força (N)', color='gray')
    
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax_force.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

    plt.tight_layout()
    plt.savefig(f'fig_linear_positions_{scenario_name.lower().replace(" ", "_")}.pdf', bbox_inches='tight')
    plt.close(fig)

def plot_angular_positions(t_eval, sol_dense, scenario_name):
    plt.rcParams.update({'font.size': 18})
    eta = sol_dense.sol(t_eval)[:6, :]
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(t_eval, np.rad2deg(eta[3, :]), label=r'Roll ($\phi$)')
    ax.plot(t_eval, np.rad2deg(eta[4, :]), label=r'Pitch ($\theta$)')
    ax.plot(t_eval, np.rad2deg(eta[5, :]), label=r'Yaw ($\psi$)')
    ax.set_ylabel('Posição Angular (graus)')
    ax.set_title(f'Posições Angulares (Ângulos de Euler) - {scenario_name}')
    ax.set_xlabel('Tempo (s)')
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig(f'fig_angular_positions_{scenario_name.lower().replace(" ", "_")}.pdf', bbox_inches='tight')
    plt.close(fig)

def plot_linear_velocities(t_eval, sol_dense, scenario_name):
    plt.rcParams.update({'font.size': 18})
    nu = sol_dense.sol(t_eval)[6:, :]
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(t_eval, nu[0, :], label='Velocidade de Surge (u)', linestyle='--', linewidth=3.5, zorder=10)
    ax.plot(t_eval, nu[1, :], label='Velocidade de Sway (v)', linewidth=2)
    ax.plot(t_eval, nu[2, :], label='Velocidade de Heave (w)', linewidth=2)
    ax.set_ylabel('Velocidade Linear (m/s)')
    ax.set_title(f'Velocidades Lineares no Ref. do Corpo - {scenario_name}')
    ax.set_xlabel('Tempo (s)')
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig(f'fig_linear_velocities_{scenario_name.lower().replace(" ", "_")}.pdf', bbox_inches='tight')
    plt.close(fig)

def plot_angular_velocities(t_eval, sol_dense, scenario_name):
    plt.rcParams.update({'font.size': 18})
    nu = sol_dense.sol(t_eval)[6:, :]
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(t_eval, np.rad2deg(nu[3, :]), label='Taxa de Roll (p)')
    ax.plot(t_eval, np.rad2deg(nu[4, :]), label='Taxa de Pitch (q)')
    ax.plot(t_eval, np.rad2deg(nu[5, :]), label='Taxa de Yaw (r)')
    ax.set_ylabel('Velocidade Angular (graus/s)')
    ax.set_title(f'Velocidades Angulares no Ref. do Corpo - {scenario_name}')
    ax.set_xlabel('Tempo (s)')
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig(f'fig_angular_velocities_{scenario_name.lower().replace(" ", "_")}.pdf', bbox_inches='tight')
    plt.close(fig)


print("Iniciando a simulação com modelo dinâmico completo...")
t_span = [0, 15]
s0 = np.zeros(12)

sol_mission = solve_ivp(usv_dynamics, t_span, s0, dense_output=True, method='RK45')
print("Simulação finalizada.")

print("\nGerando gráficos para o cenário de Pouso (4 arquivos)...")
t_plot_land = np.linspace(0, 9, 900)
plot_linear_positions(t_plot_land, sol_mission, "HUAUV Landing")
plot_angular_positions(t_plot_land, sol_mission, "HUAUV Landing")
plot_linear_velocities(t_plot_land, sol_mission, "HUAUV Landing")
plot_angular_velocities(t_plot_land, sol_mission, "HUAUV Landing")
print("Gráficos de pouso salvos.")

print("\nGerando gráficos para o cenário de Decolagem (4 arquivos)...")
t_plot_takeoff = np.linspace(9, 15, 600)
plot_linear_positions(t_plot_takeoff, sol_mission, "HUAUV Takeoff")
plot_angular_positions(t_plot_takeoff, sol_mission, "HUAUV Takeoff")
plot_linear_velocities(t_plot_takeoff, sol_mission, "HUAUV Takeoff")
plot_angular_velocities(t_plot_takeoff, sol_mission, "HUAUV Takeoff")
print("Gráficos de decolagem salvos.")

print("\nProcesso completo. 8 arquivos PDF foram gerados com o modelo atualizado.")