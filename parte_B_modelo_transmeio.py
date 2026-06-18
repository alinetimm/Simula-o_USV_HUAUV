"""
PARTE B — Núcleo do modelo trans-meio do HyDrone (Evald et al., 2026)
=====================================================================
Implementa o canal VERTICAL da travessia ar<->água, que concentra toda a
física trans-meio do modelo: peso, empuxo hidrostático com volume submerso
V_sub(z), arrasto interpolado entre ar e água, efeito de solo (Cheeseman &
Bennett) e massa adicional interpolada. É o ponto de partida ("começar") do
lado SIMULADO do overlay; os canais rotacional/horizontal e o controlador PID
de trajetória completa entram como incremento sobre esta base.

Convenção: z para CIMA (inercial), superfície da água em z=0.
  z > 0  -> ar          (V_sub = 0)
  z < 0  -> submerso     (V_sub cresce até V)

Filosofia de validação (protocolo LaTeX, Sargent): ESTRUTURAL, não numérica.
O modelo roda com os parâmetros ORIGINAIS do paper (m=1,3884 kg). A diferença
para o protótipo (~10 kg) é objeto de discussão. Por isso este script roda os
DOIS conjuntos de parâmetros lado a lado e evidencia a divergência estrutural
que o próprio protocolo prevê: o modelo do paper é POSITIVAMENTE flutuante
(emerge sozinho); o protótipo é NEGATIVAMENTE flutuante (afunda sozinho).

DEPS: pip install numpy scipy matplotlib
"""

import numpy as np
from scipy.integrate import solve_ivp

# ──────────────────────────────────────────────────────────────────
# PARÂMETROS  (Listagem lst:params do protocolo + valores do protótipo)
# ──────────────────────────────────────────────────────────────────
PARAMS_PAPER = {
    'nome': 'paper',
    'm':      1.3884,        # kg
    'V':      1.5427e-3,     # m^3
    'g':      9.8066,
    'rho_w':  997.0,
    'rho_a':  1.293,
    'r_prop': 0.12,          # m (efeito de solo)
    'z_T':    0.12,          # m, meia-altura da zona de transição (geom. casulo)
    # arrasto vertical [N/(m/s)] linear, por meio (hipótese do paper)
    'D_ar':   0.20,
    'D_agua': 25.0,
    # massa adicional vertical na água [kg] (≈ rho_w * V para esfera)
    'ma_agua': 1.5,
    'k_ge_max': 2.0,         # teto do efeito de solo
}
# Protótipo: mesma estrutura, massa real e (provisoriamente) V do CAD a inserir.
PARAMS_PROTO = dict(PARAMS_PAPER, nome='proto', m=10.0, V=1.5427e-3,
                    D_agua=120.0, ma_agua=8.0)


# ──────────────────────────────────────────────────────────────────
# GEOMETRIA E FORÇAS
# ──────────────────────────────────────────────────────────────────
def v_sub(z, p):
    """Volume submerso (Eq. V_sub do protocolo) com transição LINEAR entre os
    regimes — a forma adotada na implementação didática do paper. z para cima,
    superfície em 0. Plug-in da forma analítica esfera+cilindros entra aqui."""
    zT, V = p['z_T'], p['V']
    if z >= zT:
        return 0.0
    if z <= -zT:
        return V
    return V * (zT - z) / (2.0 * zT)


def frac_sub(z, p):
    """Fração submersa em [0,1] — usada p/ interpolar arrasto e massa adicional."""
    return v_sub(z, p) / p['V']


def empuxo(z, p):
    """Empuxo hidrostático [N], +para cima. F_b = rho_w * V_sub(z) * g."""
    return p['rho_w'] * v_sub(z, p) * p['g']


def peso(p):
    return p['m'] * p['g']


def arrasto_z(z, w, p):
    """Arrasto vertical [N] (oposto a w). Coef. interpolado ar<->água por fração
    submersa: D(z) = (1-f) D_ar + f D_agua. Linear em w (hipótese do paper)."""
    f = frac_sub(z, p)
    D = (1 - f) * p['D_ar'] + f * p['D_agua']
    return -D * w


def massa_adic_z(z, p):
    """Massa adicional vertical [kg], interpolada: ~0 no ar, ma_agua na água."""
    return frac_sub(z, p) * p['ma_agua']


def efeito_solo(T_base, z, p):
    """Amplificação do empuxo dos motores aéreos perto da superfície
    (Cheeseman & Bennett, 1955), com teto. Só atua acima da água (z>0)."""
    if z <= 0 or z > 5 * p['r_prop']:
        return T_base
    razao = p['r_prop'] / (4.0 * z)
    if razao >= 1.0:
        return T_base * p['k_ge_max']
    return T_base * min(1.0 / (1.0 - razao**2), p['k_ge_max'])


# ──────────────────────────────────────────────────────────────────
# CONTROLE VERTICAL (mínimo, p/ comandar a travessia)
# ──────────────────────────────────────────────────────────────────
def thrust_cmd(t, z, w, p, alvo):
    """Empuxo vertical comandado [N] por um PD simples sobre z, saturado.
    'alvo(t)' devolve a altitude de referência (a trajetória de travessia).
    Reproduz qualitativamente o controlador de altitude do veículo, suficiente
    para a validação estrutural."""
    kp, kd = 8.0 * p['m'], 4.0 * p['m']
    e = alvo(t) - z
    T = peso(p) + kp * e - kd * w           # feedforward de peso + PD
    T = efeito_solo(max(T, 0.0), z, p)
    return float(np.clip(T, 0.0, 4.0 * peso(p)))


# ──────────────────────────────────────────────────────────────────
# DINÂMICA VERTICAL (canal de heave do modelo 6-DOF)
# ──────────────────────────────────────────────────────────────────
def dyn_vertical(t, s, p, alvo):
    """s = [z, w]. (m + ma(z)) w_dot = T - mg + F_b + arrasto."""
    z, w = s
    T = thrust_cmd(t, z, w, p, alvo)
    F_net = T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)
    w_dot = F_net / (p['m'] + massa_adic_z(z, p))
    return [w, w_dot]


def specific_force_z(t, z, w, p, alvo):
    """Força específica vertical medida por um acelerômetro [m/s^2] = (forças
    não-gravitacionais)/m. É a grandeza diretamente comparável ao IMU.AccZ do
    log — a âncora estrutural do overlay, já que o baro não serve."""
    T = thrust_cmd(t, z, w, p, alvo)
    return (T + empuxo(z, p) + arrasto_z(z, w, p)) / p['m']


def simular(p, alvo, s0, t_end=20.0, n=2000):
    sol = solve_ivp(dyn_vertical, [0, t_end], s0, args=(p, alvo),
                    method='DOP853', dense_output=True, rtol=1e-7, atol=1e-7,
                    max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w = sol.sol(t)
    az = np.array([specific_force_z(ti, zi, wi, p, alvo) for ti, zi, wi in zip(t, z, w)])
    fsub = np.array([frac_sub(zi, p) for zi in z])
    Fb = np.array([empuxo(zi, p) for zi in z])
    return dict(t=t, z=z, w=w, az=az, fsub=fsub, Fb=Fb, W=peso(p), sol=sol)


# ──────────────────────────────────────────────────────────────────
# DEMO: travessia ar->água e água->ar, paper vs protótipo
# ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    # trajetórias de referência de travessia (z em metros, superfície em 0)
    def alvo_descida(t):   return 1.0 - 0.25 * t      # ar -> água (mergulho)
    def alvo_subida(t):    return -3.0 + 0.30 * t      # água -> ar (emersão)

    cenarios = [('AR->ÁGUA', alvo_descida, [1.0, 0.0]),
                ('ÁGUA->AR', alvo_subida, [-3.0, 0.0])]

    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for row, (lbl, alvo, s0) in enumerate(cenarios):
        for p, c, nm in [(PARAMS_PAPER, '#1971c2', 'paper 1,39 kg'),
                         (PARAMS_PROTO, '#e8590c', 'proto 10 kg')]:
            r = simular(p, alvo, s0)
            axes[row, 0].plot(r['t'], r['z'], color=c, lw=1.8, label=nm)
            axes[row, 1].plot(r['t'], r['az'], color=c, lw=1.8, label=nm)
            axes[row, 2].plot(r['t'], r['Fb'], color=c, lw=1.8, label=f'{nm} (Fb)')
            axes[row, 2].axhline(r['W'], color=c, ls=':', lw=1.2, alpha=.7)
        axes[row, 0].axhline(0, color='k', lw=1, alpha=.4)
        axes[row, 0].set_title(f'{lbl} — z [m] (linha=superfície)')
        axes[row, 1].set_title(f'{lbl} — força específica vertical [m/s²] (≈ IMU.AccZ)')
        axes[row, 2].set_title(f'{lbl} — empuxo Fb [N] vs peso W (linha pont.)')
        for k in range(3):
            axes[row, k].grid(alpha=.3); axes[row, k].legend(fontsize=8)
            axes[row, k].set_xlabel('t [s]')
    plt.tight_layout(); plt.savefig('parte_B_transmeio.png', dpi=100); plt.close()

    # relatório de regime de flutuabilidade (argumento estrutural do protocolo)
    print("REGIME DE FLUTUABILIDADE (submerso, V_sub = V):")
    for p in (PARAMS_PAPER, PARAMS_PROTO):
        Fb = p['rho_w'] * p['V'] * p['g']; W = peso(p)
        regime = 'POSITIVO (emerge sozinho)' if Fb > W else 'NEGATIVO (afunda sozinho)'
        print(f"  {p['nome']:6s}: Fb/W = {Fb/W:.3f}  -> {regime}")
    print("Salvo: parte_B_transmeio.png")
