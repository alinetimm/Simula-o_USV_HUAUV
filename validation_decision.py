"""
validation/validation_decision.py — Lógica de decisão científica da validação
===============================================================================
Substitui o veredito binário "validado / inválido" por uma CLASSIFICAÇÃO
rastreável, com justificativa automática, que separa três fontes distintas de
falha de concordância:

    (a) falta de OBSERVABILIDADE   -> nenhum sensor mede o estado
    (b) falta de EXCITAÇÃO conhecida -> entrada desconhecida em unidades físicas
        e/ou evento balístico/controlado (Ljung 1999: sem input rico e conhecido,
        a planta não é identificável nem validável)
    (c) DISCORDÂNCIA com input conhecido -> aí sim mede-se o modelo (amplitude,
        forma, fase)

Categorias de saída:
    VALIDADO                    concordância quantitativa (R²>0,7; Theil U<0,3)
    PARCIALMENTE_VALIDADO       tendência capturada (R²>0)
    REJEITADO_AMPLITUDE         correlação alta porém amplitude fora do limite
                                físico (ρ é cego à amplitude — gate essencial)
    REJEITADO_SEM_CORRELACAO    forma/instante divergem (ρ baixo)
    INCONCLUSIVO_SEM_EXCITACAO  observável, mas sem entrada conhecida/rica
    NAO_OBSERVAVEL              nenhum sensor para o estado
    INCONCLUSIVO                dados insuficientes na janela

Cada decisão é PURA: depende só de metadados (observabilidade, excitação) e de
estatísticas já calculadas. Nenhum parâmetro ajustável; nenhuma tentativa de
"salvar" a validação.

Referências:
  Ljung, L. (1999). System Identification: Theory for the User, 2nd ed. Prentice-Hall.
  Martin, S.C., Whitcomb, L.L. (2014). Experimental Identification of 6-DOF Coupled
    Dynamic Plant Models for Underwater Robot Vehicles. IEEE J. Ocean. Eng. 39(4).
  Prestero, T. (2001). Verification of a 6-DOF Simulation Model for the REMUS AUV.
    MSc thesis, MIT/WHOI.
"""

import numpy as np

# Critérios de aceitação (fixos, declarados — não ajustáveis para "melhorar").
LIMITES = dict(R2_bom=0.70, theil_bom=0.30, R2_parcial=0.0,
               amp_lo=0.4, amp_hi=2.5, rho_min=0.5)


# Metadados de canal para os ENSAIOS DE TRAVESSIA DE CAMPO (log_37 / log_38).
# excitacao_fisica_conhecida=False porque: (i) não há mapa PWM->força medido;
# (ii) a travessia é executada com motores em mínimo (balística); (iii) a
# dinâmica pós-evento é resposta do CONTROLADOR, não da planta em malha aberta.
CANAL_META_TRAVESSIA = {
    'roll':  dict(observavel=True,  sensor='ATT (10 Hz)',  excitacao_fisica_conhecida=False),
    'pitch': dict(observavel=True,  sensor='ATT (10 Hz)',  excitacao_fisica_conhecida=False),
    'yaw':   dict(observavel=True,  sensor='ATT (10 Hz)',  excitacao_fisica_conhecida=False),
    'sf_up': dict(observavel=True,  sensor='IMU (25 Hz)',  excitacao_fisica_conhecida=False),
    'heave': dict(observavel=False, sensor='— (sem profundidade confiável)', excitacao_fisica_conhecida=False),
    'surge': dict(observavel=False, sensor='— (sem GPS/DVL/acústico)',       excitacao_fisica_conhecida=False),
    'sway':  dict(observavel=False, sensor='— (sem GPS/DVL/acústico)',       excitacao_fisica_conhecida=False),
}


def classify_validation(canal, m, rho, amp_ratio, aligned, meta=None, lim=LIMITES):
    """Classifica um canal. Retorna (categoria, justificativa).

    canal      : 'roll'|'pitch'|'sf_up'|'yaw'|'surge'|'sway'|'heave'
    m          : dict de métricas (R2, TheilU, RMSE, ...)
    rho        : pico de correlação cruzada
    amp_ratio  : std_sim/std_exp na janela
    aligned    : flag do gate (ρ + amplitude + não-no-teto) de synchronize
    meta       : dict {observavel, sensor, excitacao_fisica_conhecida};
                 se None, usa CANAL_META_TRAVESSIA[canal]
    """
    meta = meta or CANAL_META_TRAVESSIA.get(canal, dict(
        observavel=True, sensor='?', excitacao_fisica_conhecida=False))

    # (a) sem sensor -> não observável
    if not meta['observavel']:
        return ('NAO_OBSERVAVEL',
                f"estado nao medido ({meta['sensor']}); nenhum sensor observa este DOF")

    # (b) sem entrada conhecida em unidades físicas -> não dá para validar a planta
    if not meta['excitacao_fisica_conhecida']:
        evid = ''
        if np.isfinite(amp_ratio):
            evid = f" [evidencia: amp sim/exp={amp_ratio:.1f}x, rho={rho:.2f}]"
        return ('INCONCLUSIVO_SEM_EXCITACAO',
                "entrada fisica desconhecida (sem mapa PWM->forca) e evento "
                "balistico/controlado: dinamica observada e' resposta do "
                "controlador, nao da planta em malha aberta" + evid)

    # (c) entrada conhecida e observável -> mede-se de fato o modelo
    if not np.isfinite(m.get('R2', np.nan)):
        return ('INCONCLUSIVO', 'dados insuficientes na janela de comparacao')
    if np.isfinite(amp_ratio) and not (lim['amp_lo'] <= amp_ratio <= lim['amp_hi']):
        return ('REJEITADO_AMPLITUDE',
                f"correlacao presente (rho={rho:.2f}) porem amplitude sim/exp="
                f"{amp_ratio:.1f}x fora do limite fisico [{lim['amp_lo']},{lim['amp_hi']}]")
    if (not aligned) or rho < lim['rho_min']:
        return ('REJEITADO_SEM_CORRELACAO',
                f"forma/instante divergem (rho={rho:.2f})")
    if m['R2'] > lim['R2_bom'] and m['TheilU'] < lim['theil_bom']:
        return ('VALIDADO', f"R2={m['R2']:.2f}, TheilU={m['TheilU']:.2f}, rho={rho:.2f}")
    if m['R2'] > lim['R2_parcial']:
        return ('PARCIALMENTE_VALIDADO',
                f"tendencia capturada (R2={m['R2']:.2f}, TheilU={m['TheilU']:.2f})")
    return ('REJEITADO', f"R2={m['R2']:.2f} (modelo nao explica a variancia)")


def channel_meta(canal):
    """Acesso aos metadados de observabilidade/excitação de um canal."""
    return CANAL_META_TRAVESSIA.get(canal)
