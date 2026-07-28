import os
import sys
import matplotlib
matplotlib.use('Agg')
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from hydro import hidrostatica

# Configuração única de massa/geometria (docs/DECISOES.md, 2026-07-28):
# m_usv=24,37837kg (com a caixa de hardware, o único KG medido), KG=0,1328.
m_usv = 24.37837
I_xx, I_yy, I_zz = 3.95093, 2.24630, 5.86435
L, B = 1.27616, 1.000
g = 9.81
rho_water = 1025

# GM_T_NOMINAL, GM_L_NOMINAL, A_wp_nom: derivados da geometria do casco via
# src/hydro.py, não mais constantes digitadas.
_hid = hidrostatica(m=m_usv, rho=rho_water, L=L, s=0.601, d=0.220, KG=0.1328)
GM_T_NOMINAL, GM_L_NOMINAL, A_wp_nom = _hid['GM_T'], _hid['GM_L'], _hid['A_wp']

m_HUAUV = 10.0
r_pad_diagonal = np.array([L / 4, B / 4, -0.2])


LAND_START, LAND_DURATION = 2.0, 1.5
TAKEOFF_START = 10.0
MAX_THRUST_FACTOR = 1.4

M_RB = np.diag([m_usv, m_usv, m_usv, I_xx, I_yy, I_zz])

MA = np.zeros((6,6))
MA[0,0], MA[1,1], MA[2,2] = 1.10, 17.59, 17.59
MA[3,3], MA[4,4], MA[5,5] = 0.35, 0.212, 0.53
MA[2,4] = 2.81; MA[4,2] = 2.81 

D_lin_base = np.zeros(6)
D_lin_base[2] = 1500.0
D_lin_base[3] = 300.0
D_lin_base[4] = 200.0
Z_q_lin = 1.79 

D_quad_base = np.array([24.6, 172.2, 800.0, 500.0, 400.0, 0.716])

def get_huauv_forces(t):
    thrust = 0.0
    if t < LAND_START: thrust = m_HUAUV * g
    elif t < LAND_START + LAND_DURATION: 
        alpha = (t - LAND_START) / LAND_DURATION
        thrust = m_HUAUV * g * (1 - alpha)
    elif t < TAKEOFF_START: thrust = 0.0
    else: thrust = m_HUAUV * g * MAX_THRUST_FACTOR
    
    return max(0, m_HUAUV * g - thrust)

def massa_pousada(t):
    """Massa do HUAUV que o casco sustenta no instante t. Este script não
    modela uma rampa de decolagem gradual (sem SPIKE_DURATION/
    LIFTOFF_DURATION como nos demais scripts) — o pulso de empuxo em
    TAKEOFF_START é um degrau, não uma rampa; por isso a massa pousada cai a
    zero exatamente em TAKEOFF_START, não numa janela de liftoff separada.
    m_HUAUV enquanto pousado (do fim da rampa de pouso até o início da
    decolagem), 0 fora disso. Corrige docs/ACHADOS_AUDITORIA.md seção
    12.1/13.4 (docs/DECISOES.md, 2026-07-28) — a rigidez restauradora usava
    m_usv sozinho."""
    land_end = LAND_START + LAND_DURATION
    return m_HUAUV if land_end <= t < TAKEOFF_START else 0.0

def usv_dynamics(t, s, M_inv, params):
    eta, nu = s[:6], s[6:]
    gm_t_fac, gm_l_fac, m_fac = params

    D = np.diag(D_lin_base + D_quad_base * np.abs(nu))
    D[2,4], D[4,2] = Z_q_lin, Z_q_lin


    m_curr = m_usv * m_fac + massa_pousada(t)
    W_curr = m_curr * g

    g_eta = np.zeros(6)
    g_eta[2] = rho_water * g * A_wp_nom * eta[2]
    g_eta[3] = W_curr * (GM_T_NOMINAL * gm_t_fac) * np.sin(eta[3])
    g_eta[4] = W_curr * (GM_L_NOMINAL * gm_l_fac) * np.sin(eta[4])

    F_z = get_huauv_forces(t)
    tau_ext = np.zeros(6)
    tau_ext[2] = F_z
    tau_ext[3] = r_pad_diagonal[1] * F_z
    tau_ext[4] = -r_pad_diagonal[0] * F_z
    
    nu_dot = M_inv @ (tau_ext - D @ nu - g_eta)
    return np.concatenate([nu, nu_dot])

def run_case(gm_t_fac=1.0, gm_l_fac=1.0, m_fac=1.0):
    m_c = m_usv * m_fac
    I_fac = [I_xx*m_fac, I_yy*m_fac, I_zz*m_fac]
    M_tot = np.diag([m_c]*3 + I_fac) + MA
    
    sol = solve_ivp(usv_dynamics, [0, 15], np.zeros(12), 
                    args=(np.linalg.inv(M_tot), (gm_t_fac, gm_l_fac, m_fac)),
                    method='RK45', t_eval=np.linspace(0, 15, 600))
    return sol

sol_nom = run_case()
sol_gmt_low, sol_gmt_high = run_case(gm_t_fac=0.8), run_case(gm_t_fac=1.2)
sol_gml_low, sol_gml_high = run_case(gm_l_fac=0.8), run_case(gm_l_fac=1.2)
sol_m_low, sol_m_high = run_case(m_fac=0.8), run_case(m_fac=1.2)


def save_plot(filename, title, ylabel, t, y_nom, y_low, y_high, unit_conv=1):
    plt.figure(figsize=(16, 15))
    plt.plot(t, y_low*unit_conv, 'b--', label='-20% Parâmetro')
    plt.plot(t, y_nom*unit_conv, 'r-', linewidth=2, label='Nominal')
    plt.plot(t, y_high*unit_conv, 'g-.', label='+20% Parâmetro')
    plt.title(title, fontsize=24); plt.ylabel(ylabel, fontsize=22); plt.xlabel('Tempo [s]', fontsize=22)
    plt.xticks(fontsize=22); plt.yticks(fontsize=22)
    plt.grid(True); plt.legend(fontsize=22); plt.tight_layout()
    plt.savefig(filename); plt.close()

save_plot('fig_sensibilidade_roll.pdf', 'Sensibilidade: Roll vs GM_T', 
          r'Roll ($\phi$) [graus]', sol_nom.t, sol_nom.y[3], sol_gmt_low.y[3], sol_gmt_high.y[3], 180/np.pi)

save_plot('fig_sensibilidade_pitch.pdf', 'Sensibilidade: Pitch vs GM_L', 
          r'Pitch ($\theta$) [graus]', sol_nom.t, sol_nom.y[4], sol_gml_low.y[4], sol_gml_high.y[4], 180/np.pi)

save_plot('fig_sensibilidade_heave.pdf', 'Sensibilidade: Heave vs Massa', 
          r'Heave (z) [m]', sol_nom.t, sol_nom.y[2], sol_m_low.y[2], sol_m_high.y[2])