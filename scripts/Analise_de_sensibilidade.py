import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica

# Configuração única de massa/geometria (docs/DECISOES.md, 2026-07-28):
# m_usv=24,37837kg (com a caixa de hardware, o único KG medido), KG=0,1328.
# GM_T, GM_L, A_wp: derivados da geometria do casco (docs/ACHADOS_AUDITORIA.md
# seção 3) via src/hydro.py, não mais constantes digitadas.
m_usv = 24.37837
I_xx_cad, I_yy_cad, I_zz_cad = 3.95093, 2.24630, 5.86435
L, B, H = 1.27616, 1.000, 0.2993
m_HUAUV = 10.0
r_pad = np.array([L / 4, B / 4, -0.2])
g = 9.81
rho_water = 1025

n_rotors = 4
R_rotor = 0.17
k_ge_max = 1.8
c_ge = 1.0
_hid = hidrostatica(m=m_usv, rho=rho_water, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T, GM_L, A_wp = _hid['GM_T'], _hid['GM_L'], _hid['A_wp']

LAND_START, LAND_DURATION = 2.0, 1.5
TAKEOFF_START, SPIKE_DURATION, LIFTOFF_DURATION = 10.0, 0.5, 0.3
MAX_THRUST_FACTOR = 1.4

def get_coriolis_matrix(nu, MA):
    """
    Calcula a matriz de Coriolis e centrípeta C(nu) = CRB(nu) + CA(nu).
    Usa a matriz de massa adicionada (MA) fornecida para consistência na sensibilidade.
    """
    m = m_usv
    Ixx, Iyy, Izz = I_xx_cad, I_yy_cad, I_zz_cad
    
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

def get_ground_effect_coeff(z_rel, R):
    """Calcula o coeficiente de amplificação do Efeito Solo (k_ge)."""
    if z_rel <= 0: return k_ge_max
    k_ge = 1 + (k_ge_max - 1) / (1 + (z_rel / (c_ge * R)))**2
    return k_ge

def get_huauv_forces(t, s_usv):
    """
    Modela a força vertical total (Peso + Downwash) do HUAUV no USV.
    Modelo detalhado, consistente com os outros scripts.
    """
    z_deck = s_usv[2] 
    F_static, thrust = 0.0, 0.0
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION

    if t < LAND_START:
        z_huauv = 1.0; thrust = m_HUAUV * g
    elif t < land_end:
        progress = (t - LAND_START) / LAND_DURATION
        z_huauv = 1.0 * (1 - progress); thrust = m_HUAUV * g
    elif t < TAKEOFF_START:
        z_huauv = 0.0; F_static = m_HUAUV * g; thrust = 0.0
    elif t < spike_end:
        z_huauv = 0.0
        progress = (t - TAKEOFF_START) / SPIKE_DURATION
        thrust = m_HUAUV * g * (1 + progress * (MAX_THRUST_FACTOR - 1))
    elif t < liftoff_end:
        progress = (t - spike_end) / LIFTOFF_DURATION
        z_huauv = 1.0 * progress; thrust = m_HUAUV * g * MAX_THRUST_FACTOR
    else:
        z_huauv = 1.0; thrust = m_HUAUV * g

    z_relative = z_huauv - z_deck
    
    if thrust > 0 and z_relative < (5 * R_rotor):
        F_downwash = get_ground_effect_coeff(z_relative, R_rotor) * thrust
    elif thrust > 0:
        F_downwash = thrust
    else:
        F_downwash = 0.0

    return F_static + F_downwash

def massa_pousada(t):
    """Massa do HUAUV que o casco sustenta (contribui ao deslocamento e à
    rigidez restauradora) no instante t: m_HUAUV enquanto ele está sobre o
    convés (do fim do pouso ao fim da decolagem), 0 antes do contato. Mesma
    máquina de fases de get_huauv_forces. Corrige
    docs/ACHADOS_AUDITORIA.md seção 12.1/13.4 (docs/DECISOES.md,
    2026-07-27/28): a rigidez restauradora usava m_usv sozinho, subestimando-a
    enquanto o HUAUV está pousado."""
    land_end = LAND_START + LAND_DURATION
    spike_end = TAKEOFF_START + SPIKE_DURATION
    liftoff_end = spike_end + LIFTOFF_DURATION
    return m_HUAUV if land_end <= t < liftoff_end else 0.0

def usv_dynamics(t, s, M_inv, MA_varied, D_coeffs):
    """Função principal da dinâmica do USV para o solver ODE."""
    eta, nu = s[:6], s[6:]
    

    C = get_coriolis_matrix(nu, MA_varied)
    

    X_uu, Y_vv, Z_w, Z_ww, K_p, K_pp, M_q, M_qq, N_rr, Z_q = D_coeffs
    D = np.zeros((6,6))
    D[0,0] = X_uu * abs(nu[0]); D[1,1] = Y_vv * abs(nu[1])
    D[2,2] = Z_w + Z_ww * abs(nu[2]); D[3,3] = K_p + K_pp * abs(nu[3])
    D[4,4] = M_q + M_qq * abs(nu[4]); D[5,5] = N_rr * abs(nu[5])
    D[2,4] = Z_q; D[4,2] = Z_q
    

    phi, theta = eta[3], eta[4]
    g_eta = np.zeros(6)
    g_eta[2] = rho_water * g * A_wp * eta[2]
    m_total = m_usv + massa_pousada(t)
    g_eta[3] = GM_T * (m_total * g) * np.sin(phi)
    g_eta[4] = GM_L * (m_total * g) * np.sin(theta)
    

    F_HUAUV_z = get_huauv_forces(t, s)
    tau_HUAUV = np.zeros(6)
    tau_HUAUV[2] = F_HUAUV_z
    tau_HUAUV[3] = r_pad[1] * F_HUAUV_z
    tau_HUAUV[4] = -r_pad[0] * F_HUAUV_z
    

    nu_dot = M_inv @ (tau_HUAUV - C @ nu - D @ nu - g_eta)
    

    c_phi, s_phi = np.cos(phi), np.sin(phi)
    c_theta, s_theta = np.cos(theta), np.sin(theta)
    c_psi, s_psi = np.cos(eta[5]), np.sin(eta[5])
    if abs(c_theta) < 1e-9: c_theta = 1e-9
    
    J1 = np.array([[c_psi*c_theta, -s_psi*c_phi+c_psi*s_theta*s_phi, s_psi*s_phi+c_psi*c_phi*s_theta],
                   [s_psi*c_theta, c_psi*c_phi+s_phi*s_theta*s_psi, -c_psi*s_phi+s_theta*s_psi*c_phi],
                   [-s_theta, c_theta*s_phi, c_theta*c_phi]])
    J2 = np.array([[1, s_phi*np.tan(theta), c_phi*np.tan(theta)],
                   [0, c_phi, -s_phi],
                   [0, s_phi/c_theta, c_phi/c_theta]])
    J = np.block([[J1, np.zeros((3,3))], [np.zeros((3,3)), J2]])
    eta_dot = J @ nu
    
    return np.concatenate([eta_dot, nu_dot])

def run_simulation(variation_factor=1.0):
    """
    Roda uma simulação completa do USV, aplicando um fator de variação
    nos parâmetros hidrodinâmicos (massa adicionada e amortecimento).
    """
    MRB = np.diag([m_usv, m_usv, m_usv, I_xx_cad, I_yy_cad, I_zz_cad])

    MA_base = np.zeros((6, 6))
    MA_base[0,0] = 0.05 * m_usv; MA_base[1,1] = 0.8 * m_usv
    MA_base[2,2] = 0.8 * m_usv; MA_base[3,3] = 0.1 * I_xx_cad
    MA_base[4,4] = 0.1 * I_yy_cad; MA_base[5,5] = 0.1 * I_zz_cad
    Z_qdot = -0.1 * m_usv * L
    MA_base[2,4] = Z_qdot; MA_base[4,2] = Z_qdot
    MA_varied = MA_base * variation_factor

    M = MRB + MA_varied
    M_inv = np.linalg.inv(M)

    D_coeffs_base = [24.6, 172.2, 1500, 800, 300, 500, 200, 400, 0.716, -0.05 * m_usv * L**2]
    D_coeffs_varied = [coeff * variation_factor for coeff in D_coeffs_base]

    t_span = [0, 15]; s0 = np.zeros(12)
    sol = solve_ivp(
        usv_dynamics, t_span, s0,
        args=(M_inv, MA_varied, D_coeffs_varied),
        dense_output=True, method='RK45'
    )
    return sol

def plot_sensitivity_analysis(t_eval, sol_nominal, sol_pessimistic, sol_optimistic):
    """
    Plota os resultados da análise de sensibilidade para Heave e Pitch.
    """
    plt.rcParams.update({'font.size': 18})
    eta_nom = sol_nominal.sol(t_eval)[:6, :]; eta_pes = sol_pessimistic.sol(t_eval)[:6, :]
    eta_opt = sol_optimistic.sol(t_eval)[:6, :]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 12), sharex=True)
    

    ax1.plot(t_eval, eta_pes[2, :], 'b--', label='Limite Inferior (-20%)')
    ax1.plot(t_eval, eta_opt[2, :], 'g-.', label='Limite Superior (+20%)')
    ax1.plot(t_eval, eta_nom[2, :], 'r-', linewidth=2.5, label='Nominal')
    ax1.fill_between(t_eval, eta_pes[2, :], eta_opt[2, :], color='gray', alpha=0.2, label='Envelope de Incerteza')
    ax1.set_ylabel('Heave (z) [m]'); ax1.set_title('Análise de Sensibilidade dos Parâmetros Hidrodinâmicos')
    ax1.grid(True); ax1.legend()


    ax2.plot(t_eval, np.rad2deg(eta_pes[4, :]), 'b--')
    ax2.plot(t_eval, np.rad2deg(eta_opt[4, :]), 'g-.')
    ax2.plot(t_eval, np.rad2deg(eta_nom[4, :]), 'r-', linewidth=2.5)
    ax2.fill_between(t_eval, np.rad2deg(eta_pes[4, :]), np.rad2deg(eta_opt[4, :]), color='gray', alpha=0.2)
    ax2.set_ylabel(r'Pitch ($\theta$) [graus]'); ax2.set_xlabel('Tempo (s)')
    ax2.grid(True)
    
    plt.tight_layout()
    plt.savefig('fig_analise_sensibilidade.pdf', bbox_inches='tight')
    plt.close(fig)
    print("Gráfico da análise de sensibilidade salvo como 'fig_analise_sensibilidade.pdf'.")

print("1/3 - Rodando simulação NOMINAL (Fator=1.0)...")
sol_nominal = run_simulation(variation_factor=1.0)

print("2/3 - Rodando simulação Limite Inferior (Fator=0.8)...")
sol_pessimistic = run_simulation(variation_factor=0.8)

print("3/3 - Rodando simulação Limite Superior (Fator=1.2)...")
sol_optimistic = run_simulation(variation_factor=1.2)

print("\nSimulações de sensibilidade finalizadas.")

t_plot = np.linspace(0, 15, 1000)
plot_sensitivity_analysis(t_plot, sol_nominal, sol_pessimistic, sol_optimistic)