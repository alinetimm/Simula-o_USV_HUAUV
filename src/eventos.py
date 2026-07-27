"""
src/eventos.py — Detecção de degraus sustentados em roll/pitch (multi-evento)
================================================================================
Substitui o viés de seleção do `detect_event()` original de
`scripts/Overlay_SimVsExp.py`, que retornava só o degrau de MAIOR amplitude do
log inteiro — descartando os demais eventos, incluindo os mais representativos
(`docs/ACHADOS_AUDITORIA.md`, seção 6).

`detectar_degraus()` retorna TODOS os degraus sustentados acima de um limiar de
amplitude, respeitando uma separação temporal mínima entre eventos (evita
contar o mesmo evento duas vezes por proximidade de candidatos). `parear_eventos()`
associa os eventos de roll aos de pitch mais próximos no tempo, para compor uma
linha por evento físico em `results/tabela_validacao.csv`.

Este é um terceiro módulo em `src/`, além de `hydro.py`/`predicao.py` pedidos
explicitamente — criado para não duplicar este algoritmo em cada script novo
que precisa dele (`Overlay_SimVsExp.py`, gerador da tabela de validação,
figuras 6.1-6.4 e 6.7-6.8).
"""

import numpy as np
from scipy.ndimage import uniform_filter1d


def detectar_degraus(t, sig, min_amp=1.0, min_sep=25.0, pre=8.0, post=5.0,
                     gap=1.0, smooth=25, search=None):
    """Retorna todos os degraus sustentados de `sig(t)` com |Δ| >= min_amp,
    separados por >= min_sep segundos.

    Para cada candidato t_c, compara a mediana da janela anterior [t_c-pre,
    t_c-gap] com a posterior [t_c+gap, t_c+post] (mesmo princípio do
    detect_event original — mediana ignora outliers, gap evita medir em cima
    da própria transição). Seleção gulosa por amplitude decrescente,
    descartando candidatos a menos de min_sep de um já escolhido.

    Retorna
    -------
    list de (t_evento, delta), ordenada por tempo crescente.
    """
    s = uniform_filter1d(sig, smooth)
    lo = t[0] if search is None else max(t[0], search[0])
    hi = t[-1] if search is None else min(t[-1], search[1])
    cand = t[(t >= lo + pre) & (t <= hi - post)]

    scored = []
    for tc in cand[::5]:  # grade grosseira (~0.1s), mesmo critério de desempenho do original
        mb = (t >= tc - pre) & (t < tc - gap)
        ma = (t > tc + gap) & (t <= tc + post)
        if mb.sum() < 5 or ma.sum() < 5:
            continue
        d = np.median(s[ma]) - np.median(s[mb])
        if abs(d) >= min_amp:
            scored.append((tc, d))

    scored.sort(key=lambda x: -abs(x[1]))
    escolhidos = []
    for tc, d in scored:
        if all(abs(tc - tc2) >= min_sep for tc2, _ in escolhidos):
            escolhidos.append((tc, d))
    escolhidos.sort(key=lambda x: x[0])
    return escolhidos


def parear_eventos(eventos_roll, eventos_pitch, tolerancia=10.0):
    """Associa cada evento de roll ao evento de pitch mais próximo no tempo,
    dentro de `tolerancia` segundos. Eventos sem par (em qualquer canal)
    entram como linha própria, com o outro canal em NaN.

    Retorna lista de dicts: {t, roll, pitch, pareado}.
    """
    usados_pitch = set()
    linhas = []
    for tr, dr in eventos_roll:
        melhor = None
        melhor_dist = tolerancia
        for i, (tp, dp) in enumerate(eventos_pitch):
            if i in usados_pitch:
                continue
            dist = abs(tr - tp)
            if dist <= melhor_dist:
                melhor_dist = dist
                melhor = i
        if melhor is not None:
            tp, dp = eventos_pitch[melhor]
            usados_pitch.add(melhor)
            linhas.append(dict(t=(tr + tp) / 2, roll=dr, pitch=dp, pareado=True))
        else:
            linhas.append(dict(t=tr, roll=dr, pitch=np.nan, pareado=False))
    for i, (tp, dp) in enumerate(eventos_pitch):
        if i not in usados_pitch:
            linhas.append(dict(t=tp, roll=np.nan, pitch=dp, pareado=False))
    linhas.sort(key=lambda r: r["t"])
    return linhas
