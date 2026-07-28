"""
scripts/gerar_tabela_validacao.py — Tabela de validação evento-a-evento
============================================================================
Roda o detector multi-evento (`src/eventos.py`) nos seis logs de
`data/raw/`, pareia roll/pitch, prevê cada evento com `src/predicao.py`
(offset nominal L/4, B/4 — mesmo cenário "Diagonal Anterior" de
`scripts/Overlay_SimVsExp.py`) e grava uma linha por evento em
`results/tabela_validacao.csv`. Nenhum número é digitado — tudo vem da
leitura dos `.BIN` e das fórmulas de `src/hydro.py`/`src/predicao.py`/
`src/eventos.py`.

REESCRITO 2026-07-28 (docs/DECISOES.md): duas mudanças de fundo, não só de
colunas.

1. **Amplitude por canal, não simétrica.** `roll_medido_deg` vem da JANELA
   DE AMPLITUDE de roll (`W=6s`, `src/eventos.py:medir_amplitude`);
   `pitch_medido_deg` vem da janela de amplitude de PITCH (`W=12s`) —
   `docs/JANELAS_POR_CANAL.md` testou contaminação por deriva/abatimento
   (correlação com excursão de yaw e velocidade GPS) e não achou evidência
   para pitch, então pitch usa a janela mais larga disponível, roll continua
   restrito a `W=6s` (contaminação estabelecida por evidência de evento
   único, `docs/ACHADOS_AUDITORIA.md` seção 8). As duas janelas nunca se
   misturam — nenhuma coluna desta tabela mistura amplitude de um canal
   medida na janela do outro.

2. **Pitch não valida mais o modelo — mede o offset longitudinal do
   pouso.** O sinal de pitch nos eventos centrais (seção 5,
   `docs/ACHADOS_AUDITORIA.md`) é pequeno demais frente ao previsto (1,85°)
   para ser lido como confirmação — ver `docs/DECISOES.md`, 2026-07-28. Por
   isso `x_implicado_m`/`x_implicado_incerteza_m` (a inversão da fórmula de
   pitch) é reportado como MEDIDA, ao lado de `y_implicado_m` (a mesma
   inversão para roll, que continua sendo tratada como confirmação do
   modelo nos eventos DEGRAU).

Classificação de offset (herdada, inalterada — CONFIRMA/ANOMALO/
NAO_CLASSIFICADO, baseada em `y_implicado/Y_PAD`, o eixo que ainda valida o
modelo):
  CONFIRMA        : razão |y_implicado|/(B/4) dentro de [0.7, 1.3]
  ANOMALO         : razão fora de [0.5, 1.6] (excentricidade implausível)
  NAO_CLASSIFICADO: entre os dois — não claramente um nem outro

Classificação de evento (`roll_classificacao`/`pitch_classificacao`, NOVA,
`src/eventos.py:classificar_evento`): INDISCRIMINAVEL / RAMPA / DEGRAU /
AMBIGUO / SEM_JANELA_SUFICIENTE, com precedência SNR->RAMPA->DEGRAU->AMBIGUO
e SNR = |delta(W=6)|/SE(delta) — SE(delta) propagado do ruído ambiente
correlacionado (`docs/TAU_EMPIRICO.md`, `docs/PODER_DO_TESTE.md`), não mais
sigma bruto.
"""

import os
import sys
import csv
import datetime

import numpy as np
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica
from eventos import (detectar_degraus, parear_eventos, medir_amplitude,
                     medir_deltas_multiplos, classificar_evento)
from predicao import predizer

DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
LOGS = ["00000178.BIN", "00000179.BIN", "00000180.BIN",
        "00000181.BIN", "00000182.BIN", "00000183.BIN"]

GPS_EPOCH = datetime.datetime(1980, 1, 6, tzinfo=datetime.timezone.utc)
LEAP_SECONDS_GPS_UTC = 18  # docs/DECISOES.md — correção aplicada em docs/INVENTARIO_LOGS.md

# Geometria e massas — mesmas de scripts/Overlay_SimVsExp.py / Validacao_2026.py
M_USV = 24.37837
I_XX = 3.95093
RHO = 1025.0
G = 9.81
L = 1.27616
B = 1.000
M_HUAUV = 10.0
X_PAD, Y_PAD = L / 4, B / 4  # offset nominal "Diagonal Anterior"

FAST_WIN = (2.0, 7.0)
DRIFT_WIN = (5.0, 45.0)

CLASSIF_CONFIRMA = (0.7, 1.3)
CLASSIF_ANOMALO_FORA_DE = (0.5, 1.6)

DELTA_WS_DIAGNOSTICO = (3.0, 6.0, 12.0)


def ler_log(path):
    log = DFReader.DFReader_binary(path)
    att, gps = [], []
    while True:
        m = log.recv_msg()
        if m is None:
            break
        ty = m.get_type()
        if ty == "ATT":
            att.append([m.TimeUS / 1e6, m.Roll, m.Pitch, m.Yaw])
        elif ty == "GPS" and getattr(m, "I", 0) == 0 and m.Status >= 3:
            gps.append([m.TimeUS / 1e6, m.GWk, m.GMS])
    return np.array(att), np.array(gps)


def hora_gps_utc(gps):
    if len(gps) == 0:
        return None
    t0, gwk, gms = gps[0]
    return (GPS_EPOCH + datetime.timedelta(weeks=int(gwk), milliseconds=int(gms))
            - datetime.timedelta(seconds=LEAP_SECONDS_GPS_UTC))


def excursao(t, sig, te, win):
    m = (t >= te + win[0]) & (t < te + win[1])
    return (sig[m].max() - sig[m].min()) if m.any() else np.nan


def periodo_medido(t, sig, te, janela=8.0, fast_win=FAST_WIN):
    """Estimativa de período por cruzamentos de zero em torno do nível
    pós-evento (janela FAST_WIN), numa janela curta após o evento.

    CAVEAT (docs/ACHADOS_AUDITORIA.md seção 8): a oscilação pós-degrau NÃO é
    um decaimento livre limpo (excitação persistente por ondas, período
    disperso 38%-52% segundo o mesmo documento) — esta estimativa automática
    é ruidosa por natureza, best-effort, não deve ser lida como medição de
    precisão. O número de referência da validação central (0,604 s previsto
    vs. 0,580 s medido, seção 5.1 de docs/ACHADOS_AUDITORIA.md) foi obtido
    por método independente (não reproduzido por este estimador em lote) e é
    o número citado no README/RESULTADOS.md — não a média deste CSV."""
    steady = sig[(t >= te + fast_win[0]) & (t < te + fast_win[1])].mean()
    m = (t >= te) & (t <= te + janela)
    if m.sum() < 10 or np.isnan(steady):
        return np.nan
    tt, centrado = t[m], sig[m] - steady
    sinal = np.sign(centrado)
    idx_cruz = np.where(np.diff(sinal) != 0)[0]
    if len(idx_cruz) < 3:
        return np.nan
    t_cruz = tt[idx_cruz]
    periodos = np.diff(t_cruz[::2])  # cruzamentos alternados = mesma direção = 1 período
    return float(np.median(periodos)) if len(periodos) else np.nan


def offset_implicado(delta_deg, GM, m_usv=M_USV, m_huauv=M_HUAUV):
    """Inverte a fórmula de degrau estático: dado o degrau medido, que offset
    (x ou y) o explicaria com GM_T/GM_L geometricamente derivado?"""
    if np.isnan(delta_deg):
        return np.nan
    return (np.sin(np.radians(delta_deg)) * (m_usv + m_huauv) * GM) / m_huauv


def offset_implicado_incerteza(delta_deg, se_deg, GM, m_usv=M_USV, m_huauv=M_HUAUV):
    """Propaga SE(delta) (graus) para a incerteza do offset implicado (m),
    por derivada de 1a ordem: d(offset)/d(delta_deg) =
    radians(1)*cos(radians(delta_deg))*(m_usv+m_huauv)*GM/m_huauv."""
    if np.isnan(delta_deg) or se_deg is None or np.isnan(se_deg):
        return np.nan
    deriv = np.radians(1.0) * np.cos(np.radians(delta_deg)) * (m_usv + m_huauv) * GM / m_huauv
    return abs(deriv) * se_deg


def classificar_offset(razao):
    if np.isnan(razao):
        return "NAO_CLASSIFICADO"
    a = abs(razao)
    if CLASSIF_CONFIRMA[0] <= a <= CLASSIF_CONFIRMA[1]:
        return "CONFIRMA"
    if a < CLASSIF_ANOMALO_FORA_DE[0] or a > CLASSIF_ANOMALO_FORA_DE[1]:
        return "ANOMALO"
    return "NAO_CLASSIFICADO"


def dispersao(valores):
    vals = [v for v in valores if not np.isnan(v)]
    if len(vals) < 2:
        return np.nan
    return float(np.std(vals, ddof=1))


def medir_canal(t, sig, tc, canal):
    """Empacota amplitude+SE, classificação e diagnóstico multi-largura de
    UM canal num único dict, ou None se não há evento neste canal na linha."""
    if tc is None or np.isnan(tc):
        return None
    amp = medir_amplitude(t, sig, tc, canal)
    classif = classificar_evento(t, sig, tc, canal)
    multi = medir_deltas_multiplos(t, sig, tc, Ws=DELTA_WS_DIAGNOSTICO)
    return dict(delta=amp["delta"], se=amp["se"], W=amp["W"],
               classificacao=classif["classificacao"], snr=classif["snr"],
               amp_w3=multi[3.0], amp_w6=multi[6.0], amp_w12=multi[12.0],
               dispersao=dispersao([multi[3.0], multi[6.0], multi[12.0]]))


def main():
    hid = hidrostatica(m=M_USV, rho=RHO, L=L, s=0.601, d=0.220, KG=0.1328)
    pred = predizer(m_usv=M_USV, I_xx=I_XX, rho=RHO, g=G, V=hid["V"],
                    GM_T=hid["GM_T"], GM_L=hid["GM_L"],
                    m_HUAUV=M_HUAUV, x=X_PAD, y=Y_PAD)
    roll_previsto = pred["roll_deg"]
    pitch_previsto = pred["pitch_deg"]
    periodo_previsto = pred["periodo_roll_s"]

    linhas = []
    for logname in LOGS:
        path = os.path.join(DATA_RAW, logname)
        att, gps = ler_log(path)
        if len(att) == 0:
            continue
        t, roll, pitch, yaw = att[:, 0], att[:, 1], att[:, 2], att[:, 3]
        hora = hora_gps_utc(gps)

        ev_roll = detectar_degraus(t, roll, "roll")
        ev_pitch = detectar_degraus(t, pitch, "pitch")
        pares = parear_eventos(ev_roll, ev_pitch)

        for p in pares:
            tr, tp = p["t_roll"], p["t_pitch"]
            mr = medir_canal(t, roll, tr, "roll")
            mp = medir_canal(t, pitch, tp, "pitch")

            roll_m = mr["delta"] if mr else np.nan
            pitch_m = mp["delta"] if mp else np.nan

            y_impl = offset_implicado(roll_m, hid["GM_T"]) if mr else np.nan
            y_impl_se = offset_implicado_incerteza(roll_m, mr["se"], hid["GM_T"]) if mr else np.nan
            x_impl = offset_implicado(pitch_m, hid["GM_L"]) if mp else np.nan
            x_impl_se = offset_implicado_incerteza(pitch_m, mp["se"], hid["GM_L"]) if mp else np.nan

            razao_y = y_impl / Y_PAD if not np.isnan(y_impl) else np.nan
            razao_x = x_impl / X_PAD if not np.isnan(x_impl) else np.nan

            te_periodo = tr if tr is not None and not np.isnan(tr) else tp
            per_m = periodo_medido(t, roll, te_periodo) if te_periodo is not None and not np.isnan(te_periodo) else np.nan

            te_yaw = tr if tr is not None and not np.isnan(tr) else tp
            yaw_fast = excursao(t, yaw, te_yaw, FAST_WIN) if te_yaw is not None and not np.isnan(te_yaw) else np.nan
            yaw_drift = excursao(t, yaw, te_yaw, DRIFT_WIN) if te_yaw is not None and not np.isnan(te_yaw) else np.nan

            erro_roll = (abs(roll_m) - roll_previsto) / roll_previsto * 100 if not np.isnan(roll_m) else np.nan
            erro_pitch = (abs(pitch_m) - pitch_previsto) / pitch_previsto * 100 if not np.isnan(pitch_m) else np.nan
            erro_per = (per_m - periodo_previsto) / periodo_previsto * 100 if not np.isnan(per_m) else np.nan

            def r(x, n=4):
                return round(x, n) if x is not None and not np.isnan(x) else ""

            linhas.append({
                "log": logname, "hora_gps_utc": hora.isoformat() if hora else "",
                "t_roll": r(tr, 1), "t_pitch": r(tp, 1),
                "roll_medido_deg": r(roll_m, 2),
                "roll_incerteza_deg": r(mr["se"], 2) if mr else "",
                "roll_previsto_deg": r(roll_previsto, 2),
                "erro_roll_pct": r(erro_roll, 1),
                "roll_snr": r(mr["snr"], 1) if mr and mr["snr"] is not None else "",
                "roll_classificacao": mr["classificacao"] if mr else "",
                "roll_amp_w3_deg": r(mr["amp_w3"], 2) if mr else "",
                "roll_amp_w6_deg": r(mr["amp_w6"], 2) if mr else "",
                "roll_amp_w12_deg": r(mr["amp_w12"], 2) if mr else "",
                "roll_dispersao_deg": r(mr["dispersao"], 2) if mr else "",
                "pitch_medido_deg": r(pitch_m, 2),
                "pitch_incerteza_deg": r(mp["se"], 2) if mp else "",
                "pitch_previsto_deg": r(pitch_previsto, 2),
                "erro_pitch_pct": r(erro_pitch, 1),
                "pitch_snr": r(mp["snr"], 1) if mp and mp["snr"] is not None else "",
                "pitch_classificacao": mp["classificacao"] if mp else "",
                "pitch_amp_w3_deg": r(mp["amp_w3"], 2) if mp else "",
                "pitch_amp_w6_deg": r(mp["amp_w6"], 2) if mp else "",
                "pitch_amp_w12_deg": r(mp["amp_w12"], 2) if mp else "",
                "pitch_dispersao_deg": r(mp["dispersao"], 2) if mp else "",
                "periodo_medido_s": r(per_m, 3),
                "periodo_previsto_s": r(periodo_previsto, 3),
                "erro_periodo_pct": r(erro_per, 1),
                "y_implicado_m": r(y_impl, 4),
                "y_implicado_incerteza_m": r(y_impl_se, 4),
                "razao_y_B4": r(razao_y, 2),
                "classificacao_offset": classificar_offset(razao_y),
                "x_implicado_m": r(x_impl, 4),
                "x_implicado_incerteza_m": r(x_impl_se, 4),
                "razao_x_L4": r(razao_x, 2),
                "excursao_yaw_fastwin_deg": r(yaw_fast, 2),
                "excursao_yaw_driftwin_deg": r(yaw_drift, 2),
            })

    cols = ["log", "hora_gps_utc", "t_roll", "t_pitch",
            "roll_medido_deg", "roll_incerteza_deg", "roll_previsto_deg", "erro_roll_pct",
            "roll_snr", "roll_classificacao",
            "roll_amp_w3_deg", "roll_amp_w6_deg", "roll_amp_w12_deg", "roll_dispersao_deg",
            "pitch_medido_deg", "pitch_incerteza_deg", "pitch_previsto_deg", "erro_pitch_pct",
            "pitch_snr", "pitch_classificacao",
            "pitch_amp_w3_deg", "pitch_amp_w6_deg", "pitch_amp_w12_deg", "pitch_dispersao_deg",
            "periodo_medido_s", "periodo_previsto_s", "erro_periodo_pct",
            "y_implicado_m", "y_implicado_incerteza_m", "razao_y_B4", "classificacao_offset",
            "x_implicado_m", "x_implicado_incerteza_m", "razao_x_L4",
            "excursao_yaw_fastwin_deg", "excursao_yaw_driftwin_deg"]
    out = os.path.join(RESULTS_DIR, "tabela_validacao.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(linhas)
    print(f"  -> {out}  ({len(linhas)} eventos)")
    return linhas


if __name__ == "__main__":
    main()
