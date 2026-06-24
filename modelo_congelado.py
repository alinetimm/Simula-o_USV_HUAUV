"""
modelo_congelado.py — MODELO CONGELADO PARA VALIDAÇÃO (Hydrone J v1, 10 kg)
============================================================================
Conjunto de parâmetros com PROCEDÊNCIA RASTREÁVEL, destinado a validação
experimental. Regra de ouro: NENHUM valor aqui foi obtido ajustando o modelo
aos ensaios contra os quais ele será validado. Validar um modelo contra dados
usados para calibrá-lo é circular (Ljung, 1999).

Por isso, em relação ao modelo de trabalho anterior (PARAMS_CAD), os coeficientes
que haviam sido IDENTIFICADOS no transiente experimental (parte_D/E:
Zq=1,83; Kpz=1,45; Drot_agua=2,77) foram REMOVIDOS e substituídos por estimativas
A PRIORI (geometria/literatura), explicitamente marcadas "a validar". Os valores
do CAD (massa, inércia, volume, CoM, BG) permanecem.

Cada parâmetro tem um campo de PROCEDÊNCIA em PROV:
  'CAD'        medido no CAD (SolidWorks, montagem_novosuporte_X650)
  'GEOM'       derivado de geometria (fórmula analítica a priori)
  'LIT'        valor de literatura / ordem de grandeza
  'CONFIRMAR'  pendente de confirmação no CAD (ver notas)
  'A_VALIDAR'  estimativa a priori a ser testada pela validação (não ajustada)

NÃO usar este arquivo para tuning. Se a validação indicar discrepância, a ação
correta é (a) refinar a estimativa A PRIORI por CFD/bancada, ou (b) reportar a
discrepância — NUNCA reescrever o valor para casar com o ensaio.
"""

import numpy as np

g = 9.8066
rho_w = 997.0
rho_a = 1.293

# ════════════════════════════════════════════════════════════════════
# PARÂMETROS CONGELADOS
# ════════════════════════════════════════════════════════════════════
PARAMS_CONGELADO = dict(
    nome='hydroneJ_congelado',

    # ---- inércia/massa (CAD; tensor L no CoM) ----
    m=10.24966,            # kg
    Ixx=0.34766, Iyy=0.41660, Izz=0.38189,   # kg·m² (no CoM)
    # produtos de inércia no CoM (kg·m²) — pequenos; diagonal é boa aproximação
    Ixy=-1.357e-6, Ixz=5.693e-3, Iyz=-4.572e-6,
    CoM=(-0.15492, -0.13255, -0.01955),       # m (do CAD)

    # ---- volume de DESLOCAMENTO p/ empuxo (RESOLVIDO via doc estanque) ----
    # Doc "Sistema de coordenadas1": componentes ESTANQUES -> V_desloc=7,292 L,
    # Fb/W=0,71 (afunda com ~29 N). O material total (8,329 L) é maior e NÃO é o
    # deslocamento; é só o volume de material da montagem completa.
    V=7.29152e-3,          # m³  (deslocamento — selecao estanque, CAD)
    V_candidatos=dict(deslocamento=7.29152e-3, material_total=8.32861e-3),

    # ---- centro de empuxo e restauração (CAD: doc estanque) ----
    CoB=(-0.15084, -0.13648, -0.00844),       # m  (centroide da selecao estanque)
    BG=0.01111,            # m  (vertical, CoB-CoG do CAD)
    BG_horiz=0.00566,      # m  (offset horizontal CoB-CoG)
    # trim estático (CAD): momento constante do offset horizontal CoB-CoG.
    # trim_pitch = rho g V BG_x ; trim_roll = rho g V BG_y. |total| ~0,40 N·m.
    trim_pitch=0.291,      # N·m  (BG_x = +4,08 mm)
    trim_roll=-0.280,      # N·m  (BG_y = -3,93 mm)
    z_T=0.15,              # m  meia-altura da zona de transição (geom. casulo)

    # ---- massa adicionada (GEOM a priori; corpo ~esférico+braços) ----
    Zw=3.64,               # kg     0,5·rho_w·V_desloc (esfera)
    Kp=0.05, Mq=0.06,      # kg·m²  pequenas (esfera ideal ~0); [A_VALIDAR]
    Zq=0.0, Kpz=0.0,       # kg·m   ACOPLAMENTO ~0 a priori (corpo ~simétrico).
                           #        ANTES: 1,83/1,45 IDENTIFICADOS -> REMOVIDOS.
    # ---- arrasto (LIT / a priori; NÃO identificado) ----
    D_ar=0.5, D_agua=150.0,        # heave linear [N/(m/s)]  [A_VALIDAR]
    D2_ar=0.0, D2_agua=60.0,       # heave quadrático [N/(m/s)²] [A_VALIDAR]
    Drot_ar=0.05,                  # rot. ar  [N·m·s/rad]  [LIT]
    Drot_agua=0.6,                 # rot. água [N·m·s/rad]  [A_VALIDAR]
                                   #   ANTES: 2,77 IDENTIFICADO -> REMOVIDO.
                                   #   0,6 = ordem de grandeza (bluff body); a
                                   #   validação submersa é quem testa este valor.

    # ---- atuadores (config REAL: 4 aéreos + 3 subaquáticos) ----
    n_rotores_ar=4, L_arm=0.30,    # quadrirrotor aéreo (efeito de solo)
    n_thrusters_agua=3,            # T200 (ArduSub FRAME_CONFIG=4)
    # No submerso, os 3 T200 atuam surge/yaw/heave; ROLL e PITCH NÃO-ATUADOS
    # (passivamente estabilizados) -> alvo limpo de validação da planta.
    atuacao_rollpitch_agua=False,

    g=g, rho_w=rho_w, rho_a=rho_a,
)

# Procedência de cada parâmetro (para a tabela e o relatório).
PROV = {
    'm': 'CAD', 'Ixx': 'CAD', 'Iyy': 'CAD', 'Izz': 'CAD',
    'Ixy': 'CAD', 'Ixz': 'CAD', 'Iyz': 'CAD', 'CoM': 'CAD',
    'V': 'CAD (deslocamento, doc estanque Sistema de coordenadas1)',
    'CoB': 'CAD (centroide selecao estanque)',
    'BG': 'CAD (CoB_estanque - CoG)', 'BG_horiz': 'CAD',
    'trim_pitch': 'CAD (rho g V BG_x)', 'trim_roll': 'CAD (rho g V BG_y)',
    'z_T': 'GEOM (casulo)',
    'Zw': 'GEOM (0,5 rho V_desloc)', 'Kp': 'A_VALIDAR', 'Mq': 'A_VALIDAR',
    'Zq': 'GEOM (~0 simétrico; ERA 1,83 ajustado)',
    'Kpz': 'GEOM (~0 simétrico; ERA 1,45 ajustado)',
    'D_ar': 'A_VALIDAR', 'D_agua': 'A_VALIDAR',
    'D2_ar': 'A_VALIDAR', 'D2_agua': 'A_VALIDAR',
    'Drot_ar': 'LIT', 'Drot_agua': 'A_VALIDAR (ERA 2,77 ajustado)',
    'n_rotores_ar': 'CAD/ArduSub', 'n_thrusters_agua': 'ArduSub FRAME_CONFIG=4',
}


def regime_buoyancy(p=PARAMS_CONGELADO):
    """Fb/W para os dois candidatos de volume — para a discussão de regime
    (negativamente flutuante; valor exato pendente do envelope molhado)."""
    W = p['m'] * p['g']
    out = {}
    for k, V in p['V_candidatos'].items():
        Fb = p['rho_w'] * V * p['g']
        out[k] = dict(V=V, Fb=Fb, FbW=Fb / W, net=Fb - W)
    return out


def omega_n_apriori(p=PARAMS_CONGELADO):
    """Frequências naturais A PRIORI do modo passivo submerso (roll, pitch),
    SÓ PARA REGISTRO — predição do modelo congelado, a ser comparada à medida
    na etapa de validação (NÃO é comparação aqui). wn = sqrt(k/(I+Ia))."""
    k = p['rho_w'] * p['g'] * p['V'] * p['BG']
    return dict(
        roll=np.sqrt(k / (p['Ixx'] + p['Kp'])),
        pitch=np.sqrt(k / (p['Iyy'] + p['Mq'])),
        k_restauracao=k,
    )


if __name__ == '__main__':
    print("MODELO CONGELADO — regime de flutuabilidade:")
    for k, v in regime_buoyancy().items():
        print(f"  V_{k:9s}: Fb/W={v['FbW']:.3f}  net={v['net']:+.1f} N")
    wn = omega_n_apriori()
    print(f"\n[registro] wn a priori roll={wn['roll']:.2f} pitch={wn['pitch']:.2f} rad/s "
          f"(k={wn['k_restauracao']:.3f} N·m/rad)")
    print("Procedência: nenhum valor ajustado a ensaio. Zq/Kpz/Drot_agua "
          "(antes identificados) substituídos por estimativas a priori.")
