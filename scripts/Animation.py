import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
import os
import sys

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

try:
    ffmpeg_path = r"C:\Users\Aline\Desktop\ffmpeg-2025-07-07-git-d2828ab284-essentials_build\ffmpeg-2025-07-07-git-d2828ab284-essentials_build\bin\ffmpeg.exe"
    plt.rcParams['animation.ffmpeg_path'] = ffmpeg_path
    print("Caminho do FFmpeg configurado manualmente com sucesso.")
except Exception as e:
    print(f"Aviso: Não foi possível configurar o caminho do FFmpeg. Erro: {e}")

def get_coriolis_matrix(nu):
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

LAND_START = 2.0
LAND_DURATION = 1.5
TAKEOFF_START = 10.0
SPIKE_DURATION = 0.5
LIFTOFF_DURATION = 0.3
MAX_THRUST_FACTOR = 1.4
ANIM_TAKEOFF_DURATION = 1.5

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
    phi, theta, z = eta[3], eta[4], eta[2]
    g_vec = np.zeros(6)
    g_vec[2] = rho_water * g * A_wp * z
    m_total = m_usv + massa_pousada(t)
    g_vec[3] = GM_T * (m_total * g) * np.sin(phi)
    g_vec[4] = GM_L * (m_total * g) * np.sin(theta)
    return g_vec

def get_ground_effect_coeff(z_rel, R):
    if z_rel <= 0:
        return k_ge_max
    k_ge = 1 + (k_ge_max - 1) / (1 + (z_rel / (c_ge * R)))**2
    return k_ge

def get_huauv_forces(t, s_usv):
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
        z_huauv = 1.0 * progress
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
    c_phi, s_phi, c_theta, s_theta, c_psi, s_psi = np.cos(phi), np.sin(phi), np.cos(theta), np.sin(theta), np.cos(psi), np.sin(psi)
    if abs(c_theta) < 1e-9: c_theta = np.sign(c_theta) * 1e-9 if c_theta != 0 else 1e-9
    J1 = np.array([[c_psi*c_theta, -s_psi*c_phi+c_psi*s_theta*s_phi, s_psi*s_phi+c_psi*c_phi*s_theta], [s_psi*c_theta, c_psi*c_phi+s_phi*s_theta*s_psi, -c_psi*s_phi+s_theta*s_psi*c_phi], [-s_theta, c_theta*s_phi, c_theta*c_phi]])
    J2 = np.array([[1, s_phi*np.tan(theta), c_phi*np.tan(theta)], [0, c_phi, -s_phi], [0, s_phi/c_theta, c_phi/c_theta]])
    J = np.vstack([np.hstack([J1,np.zeros((3,3))]),np.hstack([np.zeros((3,3)),J2])])
    eta_dot = J @ nu
    return np.concatenate([eta_dot, nu_dot])

def get_drone_visual_state(time):
    max_altitude = 1.0; is_visible = False; altitude = 0.0
    land_end = LAND_START + LAND_DURATION
    anim_takeoff_end_time = TAKEOFF_START + ANIM_TAKEOFF_DURATION
    if LAND_START <= time < land_end:
        is_visible = True; progress = (time - LAND_START) / LAND_DURATION; altitude = max_altitude * (1 - progress)
    elif land_end <= time < TAKEOFF_START:
        is_visible = True; altitude = 0.0
    elif TAKEOFF_START <= time < anim_takeoff_end_time:
        is_visible = True; progress = (time - TAKEOFF_START) / ANIM_TAKEOFF_DURATION; altitude = max_altitude * progress
    return is_visible, altitude

def draw_usv_on_axis(ax, eta, time, font_size=26, drone_visible=False, drone_altitude=0.0):
    x, y, z, phi, theta, psi = eta
    ax.clear()
    deck_width, deck_height = B/2, H/4
    hull_radius, hull_separation = 0.1, B/2
    draft = 0.07
    vertical_shift = hull_radius - draft
    t_transform = plt.matplotlib.transforms.Affine2D().rotate(-phi).translate(0, vertical_shift - z) + ax.transData
    cg_above_hull_center = deck_height/2 + hull_radius
    deck = patches.Rectangle((-deck_width/2, cg_above_hull_center - deck_height/2), deck_width, deck_height, facecolor='gray', transform=t_transform)
    hull_left = patches.Circle((-hull_separation/2, 0), hull_radius, facecolor='darkred', transform=t_transform)
    hull_right = patches.Circle((hull_separation/2, 0), hull_radius, facecolor='darkred', transform=t_transform)
    ax.add_patch(deck); ax.add_patch(hull_left); ax.add_patch(hull_right)
    if drone_visible:
        drone_visual_x = r_pad[1]; drone_visual_y = cg_above_hull_center + deck_height/2 + drone_altitude
        drone_body = patches.Rectangle((drone_visual_x - 0.075, drone_visual_y), 0.15, 0.04, facecolor='black', transform=t_transform)
        ax.add_patch(drone_body); prop_radius = 0.03; arm_length = 0.12
        prop_positions = [(drone_visual_x + arm_length, drone_visual_y + 0.02), (drone_visual_x - arm_length, drone_visual_y + 0.02)]
        for pos in prop_positions:
            prop = patches.Circle(pos, prop_radius, facecolor='black', transform=t_transform); ax.add_patch(prop)
    arrow_start_y = cg_above_hull_center; pitch_indicator_len = 0.4
    arrow_dx = -pitch_indicator_len * np.sin(theta); arrow_dy = pitch_indicator_len * np.cos(theta)
    ax.arrow(0, arrow_start_y, arrow_dx, arrow_dy, head_width=0.05, head_length=0.1, fc='orange', ec='orange', transform=t_transform, length_includes_head=True)
    status_text = (
        f'Surge (x): {x*100: 5.1f} cm\n'
        f'Sway  (y): {y*100: 5.1f} cm\n'
        f'Heave (z): {z*100: 5.1f} cm\n'
        '----------\n'
        f'Roll  (φ): {np.rad2deg(phi): 5.1f} deg\n'
        f'Pitch (θ): {np.rad2deg(theta): 5.1f} deg\n'
        f'Yaw   (ψ): {np.rad2deg(psi): 5.1f} deg'
    )
    ax.text(0.98, 0.98, status_text, transform=ax.transAxes, fontsize=font_size-10,
            va='top', ha='right', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
            family='monospace')
    ax.axhline(0, color='blue', linestyle='--'); ax.set_xlim(-B/1.5, B/1.5); ax.set_ylim(-H*2, H*4)
    ax.set_aspect('equal', adjustable='box'); ax.set_title(f'Time: {time:.2f} s', fontsize=font_size-12)
    ax.grid(True); ax.tick_params(axis='both', which='major', labelsize=font_size-12)
    ax.set_xlabel('x-axis (m)', fontsize=font_size-8); ax.set_ylabel('y-axis (m)', fontsize=font_size-8)

def generate_sequence_pdf(timestamps, sol, filename):
    print(f"Gerando PDF '{filename}'...")
    fig, axes = plt.subplots(2, 2, figsize=(20, 18)); axes = axes.flatten()
    for i, time in enumerate(timestamps):
        state = sol.sol(time)
        eta = state[:6]
        is_visible, altitude = get_drone_visual_state(time)
        draw_usv_on_axis(axes[i], eta, time, font_size=30, drone_visible=is_visible, drone_altitude=altitude)
    plt.tight_layout(pad=3.0); fig.savefig(filename, bbox_inches='tight'); plt.close(fig)
    print(f"Figura '{filename}' salva.")

print("Iniciando simulação...")
t_span = [0, 25]
s0 = np.zeros(12)
sol = solve_ivp(usv_dynamics, t_span, s0, dense_output=True, method='RK45')
final_time = sol.t[-1]
print(f"Simulação finalizada em {final_time:.2f} segundos.")

landing_timestamps = [1.50, 2.75, 3.50, 6.75]
generate_sequence_pdf(landing_timestamps, sol, 'figure_landing_sequence.pdf')

takeoff_timestamps = [9.75, 10.25, 10.80, 14.00]
generate_sequence_pdf(takeoff_timestamps, sol, 'figure_takeoff_sequence.pdf')

print("\nGerando vídeo da missão completa (isso pode demorar)...")
fig_anim, ax_anim = plt.subplots(figsize=(10, 8))
fps = 25
num_frames = int(final_time * fps)
t_anim = np.linspace(0, final_time, num_frames)

def update_animation(i):
    time = t_anim[i]
    state = sol.sol(time)
    eta = state[:6]
    is_visible, altitude = get_drone_visual_state(time)
    draw_usv_on_axis(ax_anim, eta, time, font_size=22, drone_visible=is_visible, drone_altitude=altitude)
    if i % fps == 0:
        print(f"  Progresso do vídeo: {i/num_frames*100:.0f}% (Tempo: {time:.1f}s)")

ani = FuncAnimation(fig_anim, update_animation, frames=num_frames, interval=1000/fps)

try:
    ani.save('full_mission_animation.mp4', writer='ffmpeg', fps=fps, dpi=100)
    print("Vídeo 'full_mission_animation.mp4' salvo com sucesso!")
except Exception as e:
    print(f"\nERRO ao salvar o vídeo: {e}")
    print("       Verifique se o FFmpeg está instalado e no PATH do sistema.")

plt.close(fig_anim)
print("\nProcesso concluído.")