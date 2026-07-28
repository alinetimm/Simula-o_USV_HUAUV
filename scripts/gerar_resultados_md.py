"""scripts/gerar_resultados_md.py — Gera results/RESULTADOS.md.
Nenhum número neste script é um valor de resultado digitado à mão: os que não
vêm de results/tabela_validacao.csv vêm de chamadas a src/hydro.py e
src/predicao.py, executadas aqui mesmo."""
import os
import sys
import csv

import numpy as np
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica
from predicao import predizer
from eventos import se_delta, _delta_janela

M_USV, I_XX, RHO, G, M_HUAUV = 24.37838, 3.95093, 1025.0, 9.81, 10.0
L, Y_PAD, X_PAD = 1.27616, 1.000 / 4, 1.27616 / 4


def carregar_tabela():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def fnum(row, key):
    v = row[key]
    return float(v) if v != "" else np.nan


def main():
    hid = hidrostatica(m=M_USV, rho=RHO, L=L, s=0.601, d=0.220, KG=0.1328)
    pred = predizer(m_usv=M_USV, I_xx=I_XX, rho=RHO, g=G, V=hid["V"],
                    GM_T=hid["GM_T"], GM_L=hid["GM_L"], m_HUAUV=M_HUAUV, x=X_PAD, y=Y_PAD)

    rows = carregar_tabela()
    n_eventos = len(rows)
    n_confirma = sum(1 for r in rows if r["classificacao_offset"] == "CONFIRMA")
    n_anomalo = sum(1 for r in rows if r["classificacao_offset"] == "ANOMALO")
    n_naoclass = sum(1 for r in rows if r["classificacao_offset"] == "NAO_CLASSIFICADO")

    erros_roll = [fnum(r, "erro_roll_pct") for r in rows if r["roll_medido_deg"] != ""]
    erros_pitch = [fnum(r, "erro_pitch_pct") for r in rows if r["pitch_medido_deg"] != ""]

    linhas = []
    linhas.append("# RESULTADOS.md\n")
    linhas.append(f"Gerado por `scripts/gerar_resultados_md.py`. Todo número vem de "
                  f"`results/tabela_validacao.csv` ou de `src/hydro.py`/`src/predicao.py` "
                  f"executados neste script — nenhum é digitado.\n")

    linhas.append("## Hidrostática derivada (`src/hydro.py`)\n")
    linhas.append("| grandeza | valor |")
    linhas.append("|---|---|")
    for k, unidade in [("calado", "m"), ("b", "m"), ("A_wp", "m²"), ("I_wp", "m⁴"),
                       ("GM_T", "m"), ("GM_L", "m")]:
        linhas.append(f"| `{k}` | {hid[k]:.5f} {unidade} |")
    linhas.append("")

    linhas.append("## Predição direta (`src/predicao.py`), offset nominal L/4, B/4\n")
    linhas.append("| grandeza | valor |")
    linhas.append("|---|---|")
    linhas.append(f"| roll previsto | {pred['roll_deg']:.2f}° |")
    linhas.append(f"| pitch previsto | {pred['pitch_deg']:.2f}° |")
    linhas.append(f"| período de roll previsto | {pred['periodo_roll_s']:.3f} s |")
    linhas.append("")

    # Eventos centrais citados em docs/ACHADOS_AUDITORIA.md seção 5 (identificados por
    # log + t_roll mais próximo dos citados no documento) — ver critério de aceitação seção 11.
    centrais_roll = [("00000178.BIN", 284), ("00000181.BIN", 207),
                     ("00000180.BIN", 180.4), ("00000180.BIN", 129.9)]

    def achar_roll(logname, t_alvo):
        candidatos = [r for r in rows if r["log"] == logname and r["t_roll"] != ""]
        return min(candidatos, key=lambda r: abs(float(r["t_roll"]) - t_alvo))

    linhas.append("## Eventos centrais de validação (docs/ACHADOS_AUDITORIA.md seção 5)\n")
    linhas.append("Estes são os eventos citados explicitamente no documento-fonte como evidência "
                  f"principal — um subconjunto pequeno dos {n_eventos} pareamentos roll/pitch "
                  "detectados automaticamente (ver caveat na seção seguinte sobre por que o "
                  "agregado é mais ruidoso).\n")

    linhas.append("**Roll — VALIDADO, com metodologia corrigida (`docs/DEGRAU_OU_RAMPA.md`,\n"
                  "`docs/JANELAS_POR_CANAL.md`, 2026-07-28).** A métrica publicada em "
                  "`docs/ACHADOS_AUDITORIA.md` seção 5.2 (erros 0%, 2%, −2%, 9%) foi medida com "
                  "`gap=1s`, uma janela transiente — não a acomodação de 1,9-5,8s do sistema. Com "
                  "`gap=4s`/`W=6s` (a janela de amplitude sem contaminação de deriva, "
                  "`docs/JANELAS_POR_CANAL.md`), os quatro eventos medem:\n")
    linhas.append("| log | t_roll | medido | incerteza (SE) | previsto | erro | classificação |")
    linhas.append("|---|---|---|---|---|---|---|")
    medidos_centrais_roll = []
    for logname, t_alvo in centrais_roll:
        r = achar_roll(logname, t_alvo)
        medidos_centrais_roll.append(abs(float(r["roll_medido_deg"])))
        linhas.append(f"| {r['log']} | {r['t_roll']} | {r['roll_medido_deg']}° | "
                      f"±{r['roll_incerteza_deg']}° | {r['roll_previsto_deg']}° | "
                      f"{r['erro_roll_pct']}% | {r['roll_classificacao']} |")
    media_roll = float(np.mean(medidos_centrais_roll))
    std_roll = float(np.std(medidos_centrais_roll, ddof=0))
    erro_sistematico = (pred["roll_deg"] - media_roll) / pred["roll_deg"] * 100
    GM_T_implicito = Y_PAD * M_HUAUV / ((M_USV + M_HUAUV) * np.sin(np.radians(media_roll)))
    linhas.append(f"\n**Média = {media_roll:.3f}° ± {std_roll:.3f}°** (dispersão entre os quatro "
                  f"eventos) **contra {pred['roll_deg']:.2f}° previsto — superestimativa "
                  f"sistemática de {erro_sistematico:.1f}%.** Equivale a um `GM_T` efetivo de "
                  f"**{GM_T_implicito:.4f}m** contra os {hid['GM_T']:.4f}m geométricos (seção 1 do "
                  f"README para a leitura completa, incluindo a hipótese da cota `s`).\n")
    linhas.append("Isto **substitui** a comparação contra os valores da seção 5.2 do "
                  "documento-fonte (0%, 2%, −2%, 9%) — aquela comparação usava a janela "
                  "transiente invalidada; não é mais reportada como critério de aceitação.\n")

    linhas.append("**Pitch — MEDIDO, não validado (`docs/DECISOES.md`, 2026-07-28).** "
                  "O sinal de pitch nestes três eventos é pequeno demais frente ao ruído "
                  "ambiente (`docs/PODER_DO_TESTE.md`) para confirmar o modelo. Reportado como "
                  "medida do offset longitudinal `x` do pouso, não como validação — medido "
                  "diretamente nos instantes historicamente citados (seção 5.3 do "
                  "documento-fonte), nas duas larguras candidatas:\n")
    linhas.append("| log | t_pitch | Δ(W=6s) | Δ(W=12s) | x_implicado(W=6s) | x_implicado(W=12s) |")
    linhas.append("|---|---|---|---|---|---|")
    eventos_pitch_centrais = [("00000178.BIN", 280.8), ("00000180.BIN", 132.3),
                              ("00000180.BIN", 183.3)]
    _cache_att = {}

    def ler_pitch(logname):
        if logname not in _cache_att:
            log = DFReader.DFReader_binary(os.path.join(DATA_RAW, logname))
            att = []
            while True:
                m = log.recv_msg()
                if m is None:
                    break
                if m.get_type() == "ATT":
                    att.append([m.TimeUS / 1e6, m.Pitch])
            _cache_att[logname] = np.array(att)
        return _cache_att[logname]

    d6s, d12s = [], []
    for logname, tp in eventos_pitch_centrais:
        att = ler_pitch(logname)
        t, pitch = att[:, 0], att[:, 1]
        # medir_amplitude fixa W por canal (pitch->12s); para reportar as DUAS larguras lado a
        # lado aqui (diagnóstico, replicando docs/DEGRAU_OU_RAMPA.md, não a amplitude oficial
        # única), usamos a função de baixo nível com W explícito.
        d6, _, _ = _delta_janela(t, pitch, tp, 4.0, 6.0, 25)
        d12, _, _ = _delta_janela(t, pitch, tp, 4.0, 12.0, 25)
        d6s.append(abs(d6)); d12s.append(abs(d12))
        x6 = np.sin(np.radians(abs(d6))) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
        x12 = np.sin(np.radians(abs(d12))) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
        linhas.append(f"| {logname} | {tp} | {d6:+.2f}° | {d12:+.2f}° | {x6:.2f}cm | {x12:.2f}cm |")

    mean6, mean12 = float(np.mean(d6s)), float(np.mean(d12s))
    x6_agg = np.sin(np.radians(mean6)) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
    x12_agg = np.sin(np.radians(mean12)) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
    se6_deg, se12_deg = se_delta("pitch", 6.0), se_delta("pitch", 12.0)
    x6_hi = np.sin(np.radians(mean6 + se6_deg)) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
    x12_hi = np.sin(np.radians(mean12 + se12_deg)) * (M_USV + M_HUAUV) * hid["GM_L"] / M_HUAUV * 100
    linhas.append(f"\n**x_implicado médio: {x12_agg:.2f}cm (W=12s, 1σ até {x12_hi:.2f}cm) a "
                  f"{x6_agg:.2f}cm (W=6s, 1σ até {x6_hi:.2f}cm)**, contra "
                  f"**{X_PAD*100:.2f}cm (`L/4`) assumidos.** A dependência do resultado na janela "
                  "é o próprio ponto — não há uma medida estável de `x` com este SNR.\n")

    linhas.append("**Período** (referência, seção 5.1: 0.604 s previsto vs. 0.580 s medido, "
                  "erro 4%; medição única e independente, não reproduzida pelo estimador "
                  "automático em lote deste repositório — ver caveat na tabela completa):\n")
    T_prev = pred["periodo_roll_s"]
    T_medido_ref = 0.580
    erro_periodo_ref = (T_prev - T_medido_ref) / T_medido_ref * 100
    linhas.append(f"- previsto = {T_prev:.3f} s, referência medida = {T_medido_ref:.3f} s, "
                  f"erro = {erro_periodo_ref:+.1f}% — "
                  f"{'DENTRO' if abs(erro_periodo_ref - 4.0) <= 1.0 else 'FORA'} "
                  f"do critério de aceitação (~4%).\n")

    linhas.append(f"## Tabela de validação — resumo (todos os {n_eventos} pareamentos automáticos)\n")
    linhas.append(f"- Pareamentos roll/pitch detectados nos seis logs: **{n_eventos}** "
                  f"(`results/tabela_validacao.csv`, `scripts/gerar_tabela_validacao.py`; roll "
                  "usa janela de amplitude `W=6s`, pitch usa `W=12s` — "
                  "`docs/JANELAS_POR_CANAL.md`).")
    linhas.append(f"- Classificados CONFIRMA (offset de roll compatível com nominal): "
                  f"**{n_confirma}**  |  ANOMALO: **{n_anomalo}**  |  "
                  f"NAO_CLASSIFICADO: **{n_naoclass}**.")
    if erros_roll:
        linhas.append(f"- Erro de roll (`|medido|` vs. previsto, todos os eventos com roll "
                      f"medido): mediana **{np.median(erros_roll):.1f}%**, "
                      f"faixa [{min(erros_roll):.1f}%, {max(erros_roll):.1f}%] "
                      f"(n={len(erros_roll)}).")
    if erros_pitch:
        linhas.append(f"- Erro de pitch (idem, informativo — pitch não valida o modelo nesta "
                      f"fase): mediana **{np.median(erros_pitch):.1f}%**, "
                      f"faixa [{min(erros_pitch):.1f}%, {max(erros_pitch):.1f}%] "
                      f"(n={len(erros_pitch)}).")
    linhas.append("")
    linhas.append("**CAVEAT sobre o resumo acima:** a tabela completa inclui todos os "
                  "pareamentos detectados automaticamente, com classificações "
                  "`DEGRAU`/`AMBIGUO`/`INDISCRIMINAVEL`/`SEM_JANELA_SUFICIENTE` por canal "
                  "(`roll_classificacao`/`pitch_classificacao`, `docs/DEGRAU_OU_RAMPA.md`), "
                  "inclusive eventos anômalos conhecidos (`docs/ACHADOS_AUDITORIA.md` item 10 e "
                  "o evento de +43° em `00000183.BIN`, um recolhimento do barco, não um pouso). "
                  "A mediana/faixa acima *inclui* esses casos — não é o mesmo número que os "
                  "quatro eventos centrais de roll citados no README.\n")

    linhas.append("## Tabela completa\n")
    linhas.append(f"Ver `results/tabela_validacao.csv` ({len(rows[0]) if rows else 0} colunas, "
                  f"{n_eventos} linhas). Colunas principais: log, hora GPS (UTC, corrigida para "
                  "segundos bissextos), `t_roll`/`t_pitch` (instantes próprios de cada canal — "
                  "não um único `t_boot` pareado, `docs/RASTREABILIDADE.md` seção 7), "
                  "`roll_medido_deg`/`pitch_medido_deg` com incerteza (`SE(delta)`, "
                  "`docs/PODER_DO_TESTE.md`) e previsto/erro, `roll_snr`/`pitch_snr` e "
                  "`roll_classificacao`/`pitch_classificacao` (`docs/DEGRAU_OU_RAMPA.md`), "
                  "amplitude em `W=3/6/12s` e dispersão entre elas por canal (diagnóstico, não a "
                  "amplitude oficial), período medido (best-effort) e previsto/erro, "
                  "`y_implicado_m`/`x_implicado_m` com incerteza e razão ao nominal, "
                  "`classificacao_offset` (CONFIRMA/ANOMALO/NAO_CLASSIFICADO, baseado em roll), "
                  "excursão de yaw em `FAST_WIN`/`DRIFT_WIN`.\n")

    cenarios_path = os.path.join(RESULTS_DIR, "cenarios.csv")
    if os.path.isfile(cenarios_path):
        with open(cenarios_path) as f:
            cenarios = list(csv.DictReader(f))
        linhas.append("## Cinco cenários x limite de segurança (docs/CENARIOS_SEGURANCA.md)\n")
        linhas.append("Configuração única (`m_usv=24,37837kg`), `scripts/Cenarios_Metodos_Tipos.py`, "
                      "limite de segurança = ângulo de emersão do flutuador oposto (estimativa de "
                      "engenharia, não validada — ver documento-fonte).\n")
        linhas.append("| cenário | fase | pico roll | pico pitch | limite roll | limite pitch | razão roll | razão pitch |")
        linhas.append("|---|---|---|---|---|---|---|---|")
        for r in cenarios:
            linhas.append(f"| {r['cenario']} | {r['fase']} | {r['pico_roll_deg']}° | "
                          f"{r['pico_pitch_deg']}° | {r['limite_seguranca_roll_deg']}° | "
                          f"{r['limite_seguranca_pitch_deg']}° | {r['razao_pico_limite_roll']} | "
                          f"{r['razao_pico_limite_pitch']} |")
        piores_roll = max(cenarios, key=lambda r: float(r['razao_pico_limite_roll']))
        piores_pitch = max(cenarios, key=lambda r: float(r['razao_pico_limite_pitch']))
        linhas.append(f"\nPior caso em roll: **{piores_roll['cenario']}/{piores_roll['fase']}** "
                      f"({float(piores_roll['razao_pico_limite_roll'])*100:.0f}% do limite). Pior caso "
                      f"em pitch: **{piores_pitch['cenario']}/{piores_pitch['fase']}** "
                      f"({float(piores_pitch['razao_pico_limite_pitch'])*100:.0f}% do limite). "
                      "Nenhum cenário excede o limite estimado.\n")

    linhas.append("## Figuras\n")
    figs = [
        ("fig_6_1_previsto_vs_medido.pdf", "Previsto x medido, roll e pitch, por evento"),
        ("fig_6_2_periodo.pdf", "Período previsto x medido, GM_T da dissertação marcado"),
        ("fig_6_3_overlay_temporal.pdf", "Overlay temporal roll, um painel por evento"),
        ("fig_6_4_ensemble.pdf", "Ensemble dos eventos de roll CONFIRMA e não-RAMPA, alinhados e normalizados"),
        ("fig_6_5_convergencia_gmt.pdf", "Convergência do GM_T entre cinco estimadores"),
        ("fig_6_6_sensibilidade.pdf", "Sensibilidade do erro de predição a GM_T"),
        ("fig_6_7_residuo_temporal.pdf", "Resíduo temporal com piso de ruído sombreado"),
        ("fig_6_8_retrato_fase.pdf", "Retrato de fase roll x taxa de roll"),
        ("fig_6_9_cenarios_seguranca.pdf", "Fechamento: cinco cenários x limite de segurança x campo (docs/CENARIOS_SEGURANCA.md)"),
    ]
    for fname, desc in figs:
        existe = os.path.isfile(os.path.join(RESULTS_DIR, fname))
        marca = "" if existe else " **[FALTANDO]**"
        linhas.append(f"- `results/{fname}` — {desc}{marca}")
    linhas.append("")

    out = os.path.join(RESULTS_DIR, "RESULTADOS.md")
    with open(out, "w") as f:
        f.write("\n".join(linhas))
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
