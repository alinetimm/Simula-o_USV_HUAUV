"""
scripts/gerar_tabela_validacao.py — Tabela de validação evento-a-evento
============================================================================
Roda o detector multi-evento (`src/eventos.py`) nos seis logs de
`data/raw/`, pareia roll/pitch, prevê cada evento com `src/predicao.py`
(offset nominal L/4, B/4 — mesmo cenário "Diagonal Anterior" de
`scripts/Overlay_SimVsExp.py`) e grava uma linha por evento em
`results/tabela_validacao.csv`. Nenhum número é digitado — tudo vem da
leitura dos `.BIN` e das fórmulas de `src/hydro.py`/`src/predicao.py`.

Classificação de cada evento (heurística, documentada aqui — não uma
verdade-terreno confirmada visualmente, ver docs/ACHADOS_AUDITORIA.md item 10):
  CONFIRMA        : razão |offset_implicado|/(B/4) dentro de [0.7, 1.3]
  ANOMALO         : razão fora de [0.5, 1.6] (excentricidade implausível)
  NAO_CLASSIFICADO: entre os dois — não claramente um nem outro
"""

import os
import sys
import csv
import datetime

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica
from eventos import detectar_degraus, parear_eventos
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
BASELINE_WIN = (-9.0, -1.0)

CLASSIF_CONFIRMA = (0.7, 1.3)
CLASSIF_ANOMALO_FORA_DE = (0.5, 1.6)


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


def janela_std(t, sig, te, win):
    m = (t >= te + win[0]) & (t < te + win[1])
    return sig[m].std() if m.any() else np.nan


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


def offset_implicado(delta_deg, GM, eixo):
    """Inverte a fórmula de degrau estático: dado o degrau medido, que offset
    (x ou y) o explicaria com GM_T/GM_L geometricamente derivado?"""
    if np.isnan(delta_deg):
        return np.nan
    return (np.sin(np.radians(delta_deg)) * (M_USV + M_HUAUV) * GM) / M_HUAUV


def classificar(razao):
    if np.isnan(razao):
        return "NAO_CLASSIFICADO"
    a = abs(razao)
    if CLASSIF_CONFIRMA[0] <= a <= CLASSIF_CONFIRMA[1]:
        return "CONFIRMA"
    if a < CLASSIF_ANOMALO_FORA_DE[0] or a > CLASSIF_ANOMALO_FORA_DE[1]:
        return "ANOMALO"
    return "NAO_CLASSIFICADO"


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

        ev_roll = detectar_degraus(t, roll)
        ev_pitch = detectar_degraus(t, pitch)
        pares = parear_eventos(ev_roll, ev_pitch)

        for p in pares:
            te = p["t"]
            roll_m, pitch_m = p["roll"], p["pitch"]

            sigma_roll = janela_std(t, roll, te, BASELINE_WIN)
            sigma_pitch = janela_std(t, pitch, te, BASELINE_WIN)
            snr_roll = abs(roll_m) / sigma_roll if not np.isnan(roll_m) and sigma_roll else np.nan
            snr_pitch = abs(pitch_m) / sigma_pitch if not np.isnan(pitch_m) and sigma_pitch else np.nan

            off_roll = offset_implicado(roll_m, hid["GM_T"], "y")
            off_pitch = offset_implicado(pitch_m, hid["GM_L"], "x")
            razao_roll = off_roll / Y_PAD if not np.isnan(off_roll) else np.nan
            razao_pitch = off_pitch / X_PAD if not np.isnan(off_pitch) else np.nan
            razao = razao_roll if not np.isnan(razao_roll) else razao_pitch

            per_m = periodo_medido(t, roll, te)

            yaw_fast = excursao(t, yaw, te, FAST_WIN)
            yaw_drift = excursao(t, yaw, te, DRIFT_WIN)

            erro_roll = (abs(roll_m) - roll_previsto) / roll_previsto * 100 if not np.isnan(roll_m) else np.nan
            erro_pitch = (abs(pitch_m) - pitch_previsto) / pitch_previsto * 100 if not np.isnan(pitch_m) else np.nan
            erro_per = (per_m - periodo_previsto) / periodo_previsto * 100 if not np.isnan(per_m) else np.nan

            linhas.append(dict(
                log=logname, hora_gps_utc=hora.isoformat() if hora else "",
                t_boot=round(te, 1),
                roll_medido_deg=round(roll_m, 2) if not np.isnan(roll_m) else "",
                roll_previsto_deg=round(roll_previsto, 2),
                erro_roll_pct=round(erro_roll, 1) if not np.isnan(erro_roll) else "",
                pitch_medido_deg=round(pitch_m, 2) if not np.isnan(pitch_m) else "",
                pitch_previsto_deg=round(pitch_previsto, 2),
                erro_pitch_pct=round(erro_pitch, 1) if not np.isnan(erro_pitch) else "",
                periodo_medido_s=round(per_m, 3) if not np.isnan(per_m) else "",
                periodo_previsto_s=round(periodo_previsto, 3),
                erro_periodo_pct=round(erro_per, 1) if not np.isnan(erro_per) else "",
                snr_roll=round(snr_roll, 1) if not np.isnan(snr_roll) else "",
                snr_pitch=round(snr_pitch, 1) if not np.isnan(snr_pitch) else "",
                offset_implicado_m=round(off_roll if not np.isnan(off_roll) else off_pitch, 4)
                    if not (np.isnan(off_roll) and np.isnan(off_pitch)) else "",
                razao_offset_B4=round(razao, 2) if not np.isnan(razao) else "",
                excursao_yaw_fastwin_deg=round(yaw_fast, 2) if not np.isnan(yaw_fast) else "",
                excursao_yaw_driftwin_deg=round(yaw_drift, 2) if not np.isnan(yaw_drift) else "",
                classificacao=classificar(razao),
            ))

    cols = ["log", "hora_gps_utc", "t_boot", "roll_medido_deg", "roll_previsto_deg",
            "erro_roll_pct", "pitch_medido_deg", "pitch_previsto_deg", "erro_pitch_pct",
            "periodo_medido_s", "periodo_previsto_s", "erro_periodo_pct",
            "snr_roll", "snr_pitch", "offset_implicado_m", "razao_offset_B4",
            "excursao_yaw_fastwin_deg", "excursao_yaw_driftwin_deg", "classificacao"]
    out = os.path.join(RESULTS_DIR, "tabela_validacao.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(linhas)
    print(f"  -> {out}  ({len(linhas)} eventos)")
    return linhas


if __name__ == "__main__":
    main()
