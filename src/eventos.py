"""
src/eventos.py — Detecção e medição de degraus sustentados em roll/pitch
================================================================================
Duas janelas com propósitos diferentes que, até 2026-07-28, estavam
conflacadas numa única função (`docs/DECISOES.md`). Agora são explícitas,
com nomes distintos, e nenhuma função devolve amplitude medida numa janela
contaminada para aquele canal:

- **JANELA DE AMPLITUDE** (`medir_amplitude`): a ÚNICA fonte válida da
  magnitude de um degrau — a que entra em `results/tabela_validacao.csv`, no
  README, no teste de razão roll:pitch. A largura NÃO é simétrica entre
  canais: `docs/JANELAS_POR_CANAL.md` testou se o delta de cada canal em
  `W=12s` correlaciona com excursão de yaw e velocidade GPS (evidência de
  contaminação por abatimento/deriva de translação, o mesmo efeito descrito
  em `docs/ACHADOS_AUDITORIA.md` seção 8 para `DRIFT_WIN`). Roll usa `W=6s`
  — a contaminação de `W=12` está estabelecida para roll por evidência
  direta de evento (seção 8, `DRIFT_WIN`: 17° de excursão de yaw contra 3°
  em `FAST_WIN`, ~0,4 m/s de translação). Pitch usa `W=12s` — o teste de
  correlação não achou evidência de contaminação para pitch (`p=0,371` yaw,
  `p=0,165` velocidade GPS, `n=20` eventos), e roll segue a evidência de
  evento único já registrada, não este teste — só pitch estava em aberto.

- **JANELA DE DISCRIMINAÇÃO** (`medir_discriminacao`): degrau x rampa,
  sempre `W=6s` e `W=12s`, para os dois canais — testa só se `|delta|` cresce
  com a largura (rampa) ou não (degrau); nunca deve ser lida como amplitude
  reportada (`docs/DEGRAU_OU_RAMPA.md`).

O SNR usado em `classificar_evento` é `SE(delta) = σ·√(2τ/W)`, com `τ`
medido por autocorrelação direta (`docs/TAU_EMPIRICO.md`, estimador `τ_e`),
não mais `σ` bruto (`docs/DECISOES.md`, 2026-07-28) — `σ` bruto subestima a
incerteza real da diferença de duas medianas de janela, porque não conta a
correlação temporal do ruído ambiente.
"""

import numpy as np
from scipy.ndimage import uniform_filter1d

GAP_PADRAO = 4.0
SMOOTH_PADRAO = 25

# docs/JANELAS_POR_CANAL.md — largura de amplitude por canal, não simétrica
W_AMPLITUDE = {"roll": 6.0, "pitch": 12.0}

# docs/DEGRAU_OU_RAMPA.md — janela de discriminação degrau x rampa, fixa
# para os dois canais (não é fonte de amplitude, ver módulo acima)
WS_DISCRIMINACAO = (6.0, 12.0)

# docs/ACHADOS_AUDITORIA.md seção 8 — ruído ambiente, inalterado nesta fase
SIGMA = {"roll": 0.520, "pitch": 0.769}

# docs/TAU_EMPIRICO.md — τ_e (autocorrelação cai a 1/e), medido em 105,8s de
# trechos sem evento de 00000183.BIN (log mais longo, 434s)
TAU = {"roll": 2.590, "pitch": 2.934}

SNR_MINIMO = 3.0


def _delta_janela(t, sig, tc, gap, W, smooth):
    """Delta bruto (mediana depois − mediana antes) numa janela simétrica
    [tc-gap-W, tc-gap) / (tc+gap, tc+gap+W]. Bloco de construção comum às
    duas funções de janela abaixo — não chamar diretamente para reportar
    amplitude ou discriminação."""
    s = uniform_filter1d(sig, smooth)
    mb = (t >= tc - gap - W) & (t < tc - gap)
    ma = (t > tc + gap) & (t <= tc + gap + W)
    if mb.sum() < 5 or ma.sum() < 5:
        return np.nan, int(mb.sum()), int(ma.sum())
    return float(np.median(s[ma]) - np.median(s[mb])), int(mb.sum()), int(ma.sum())


def janela_disponivel(t, tc, gap=GAP_PADRAO, w_max=12.0):
    """Maior W simétrico (<=w_max) que cabe nos dois lados do log para este
    tc. Usado para marcar SEM_JANELA_SUFICIENTE sem nunca extrapolar."""
    w_antes = tc - gap - t[0]
    w_depois = t[-1] - gap - tc
    return max(0.0, min(w_antes, w_depois, w_max))


def se_delta(canal, W, gap=GAP_PADRAO):
    """Erro padrão teórico do delta medido nesta janela, propagado do ruído
    ambiente correlacionado: SE(delta) = σ·√(2τ/W) (docs/PODER_DO_TESTE.md,
    docs/TAU_EMPIRICO.md). `gap` não entra na fórmula (as duas janelas, antes
    e depois, têm largura W cada; o gap só as separa) — parâmetro mantido
    para simetria de assinatura com as demais funções, não usado no cálculo."""
    return SIGMA[canal] * np.sqrt(2 * TAU[canal] / W)


def medir_amplitude(t, sig, tc, canal, gap=GAP_PADRAO, smooth=SMOOTH_PADRAO):
    """JANELA DE AMPLITUDE — única função válida para reportar a magnitude
    de um degrau. `W` é fixo por canal (`W_AMPLITUDE`), não escolhido no
    call site, para impedir que algum chamador relate amplitude medida em
    janela contaminada para aquele canal.

    Retorna dict: delta, W (o usado), se (incerteza 1-sigma), n_antes,
    n_depois.
    """
    W = W_AMPLITUDE[canal]
    delta, na, nd = _delta_janela(t, sig, tc, gap, W, smooth)
    return dict(delta=delta, W=W, se=se_delta(canal, W, gap), n_antes=na, n_depois=nd)


def medir_discriminacao(t, sig, tc, gap=GAP_PADRAO, Ws=WS_DISCRIMINACAO, smooth=SMOOTH_PADRAO):
    """JANELA DE DISCRIMINAÇÃO degrau x rampa — sempre `W=6s` e `W=12s`,
    com as inclinações ajustadas separadamente nas janelas antes/depois de
    cada `W`. NÃO usar como amplitude — ver `medir_amplitude`.

    Retorna dict {W: {delta, slope_antes, slope_depois, n_antes, n_depois}}.
    """
    out = {}
    for W in Ws:
        delta, na, nd = _delta_janela(t, sig, tc, gap, W, smooth)
        if np.isnan(delta):
            out[W] = dict(delta=np.nan, slope_antes=np.nan, slope_depois=np.nan,
                          n_antes=na, n_depois=nd)
            continue
        mb = (t >= tc - gap - W) & (t < tc - gap)
        ma = (t > tc + gap) & (t <= tc + gap + W)
        slope_antes = float(np.polyfit(t[mb] - tc, sig[mb], 1)[0])
        slope_depois = float(np.polyfit(t[ma] - tc, sig[ma], 1)[0])
        out[W] = dict(delta=delta, slope_antes=slope_antes, slope_depois=slope_depois,
                      n_antes=na, n_depois=nd)
    return out


def medir_deltas_multiplos(t, sig, tc, Ws=(3.0, 6.0, 12.0), gap=GAP_PADRAO, smooth=SMOOTH_PADRAO):
    """Delta em várias larguras (diagnóstico de dispersão entre janelas para
    a tabela — `results/tabela_validacao.csv`, colunas `amplitude_*_wN`).
    NÃO é a janela de amplitude nem a de discriminação — só reporta como o
    delta bruto varia com W, para transparência; a amplitude oficial de cada
    canal continua vindo exclusivamente de `medir_amplitude`.

    Retorna dict {W: delta}.
    """
    return {W: _delta_janela(t, sig, tc, gap, W, smooth)[0] for W in Ws}


def classificar_evento(t, sig, tc, canal, gap=GAP_PADRAO, smooth=SMOOTH_PADRAO, k=SNR_MINIMO):
    """Classificação com precedência INDISCRIMINAVEL -> RAMPA -> DEGRAU ->
    AMBIGUO, sempre na janela de discriminação (W=6/W=12), independente da
    janela de amplitude do canal. SNR = |delta(W=6)| / SE(delta, canal, W=6)
    — substitui sigma bruto (docs/DECISOES.md, 2026-07-28).

    Retorna dict: classificacao, snr, w_disponivel, discriminacao (o dict de
    medir_discriminacao, para quem quiser os deltas/inclinações brutos).
    """
    disc = medir_discriminacao(t, sig, tc, gap=gap, smooth=smooth)
    w6, w12 = WS_DISCRIMINACAO
    w_disp = janela_disponivel(t, tc, gap=gap, w_max=w12)
    if np.isnan(disc[w6]["delta"]) or np.isnan(disc[w12]["delta"]):
        return dict(classificacao="SEM_JANELA_SUFICIENTE", snr=None,
                    w_disponivel=w_disp, discriminacao=disc)

    d6, d12 = disc[w6]["delta"], disc[w12]["delta"]
    snr = abs(d6) / se_delta(canal, w6, gap)

    if snr < k:
        classif = "INDISCRIMINAVEL"
    else:
        cresc = (abs(d12) - abs(d6)) / abs(d6) * 100 if abs(d6) > 1e-9 else np.inf
        sl_a12, sl_d12 = disc[w12]["slope_antes"], disc[w12]["slope_depois"]
        mesmo_sinal = (sl_a12 * sl_d12) > 0
        rampa = (cresc > 60) and (abs(sl_a12) > 0.1) and (abs(sl_d12) > 0.1) and mesmo_sinal
        maior, menor = max(abs(d6), abs(d12)), min(abs(d6), abs(d12))
        variacao = (maior - menor) / maior * 100 if maior > 1e-9 else 0.0
        degrau = (variacao < 25) and (abs(sl_a12) < 0.1) and (abs(sl_d12) < 0.1)
        classif = "RAMPA" if rampa else ("DEGRAU" if degrau else "AMBIGUO")

    return dict(classificacao=classif, snr=snr, w_disponivel=w_disp, discriminacao=disc)


LOCALIZACAO_GAP = 1.0
LOCALIZACAO_PRE = 8.0
LOCALIZACAO_POST = 5.0


def _delta_localizacao(t, sig, tc, smooth=SMOOTH_PADRAO):
    """Delta usado só para LOCALIZAR o candidato a evento (`gap=1s`,
    `pre=8s`, `post=5s` — os parâmetros originais deste detector, antes de
    `docs/JANELAS_POR_CANAL.md`). Deliberadamente diferente da janela de
    amplitude/discriminação: se a localização usasse a mesma janela larga
    que depois mede a amplitude, a busca gulosa por `|delta|` máximo entre
    candidatos region tenderia a convergir no `tc` que MAXIMIZA a amplitude
    reportada dentro de uma vizinhança, e não no início real da transição —
    um viés de seleção (a busca "cavando" o próprio ruído/oscilação
    pós-degrau para inflar o delta medido). Descoberto nesta fase ao
    comparar o resultado com `docs/DEGRAU_OU_RAMPA.md` (que já usava esta
    mesma separação detecção/medição): usar a janela de amplitude também
    para localizar inflava a média dos quatro eventos centrais de roll de
    1,86° para ~2,09° — mudando a leitura de "superestimativa sistemática
    de 12%" para "~1,5%", sem nenhuma mudança de dado, só de onde o
    detector escolhe medir. Ver `docs/DECISOES.md`, 2026-07-28."""
    s = uniform_filter1d(sig, smooth)
    mb = (t >= tc - LOCALIZACAO_PRE) & (t < tc - LOCALIZACAO_GAP)
    ma = (t > tc + LOCALIZACAO_GAP) & (t <= tc + LOCALIZACAO_POST)
    if mb.sum() < 5 or ma.sum() < 5:
        return np.nan
    return float(np.median(s[ma]) - np.median(s[mb]))


def detectar_degraus(t, sig, canal, min_amp=1.0, min_sep=25.0, smooth=SMOOTH_PADRAO,
                     gap=GAP_PADRAO, search=None):
    """Retorna todos os degraus sustentados de `sig(t)` com |Δ| >= min_amp,
    separados por >= min_sep segundos. A LOCALIZAÇÃO do candidato usa uma
    janela fixa e estreita (`_delta_localizacao`, `gap=1s`/`pre=8s`/
    `post=5s`), deliberadamente diferente da janela de amplitude do canal —
    ver a nota de viés de seleção no docstring de `_delta_localizacao`. O
    delta RETORNADO para cada evento já escolhido é remedido na JANELA DE
    AMPLITUDE do próprio `canal` (roll: W=6s; pitch: W=12s,
    `docs/JANELAS_POR_CANAL.md`), a única fonte válida de amplitude.

    Seleção gulosa por amplitude decrescente (na janela de localização),
    descartando candidatos a menos de min_sep de um já escolhido.

    Retorna
    -------
    list de (t_evento, delta), ordenada por tempo crescente. `delta` vem de
    `medir_amplitude`, não da janela de localização.
    """
    W = W_AMPLITUDE[canal]
    margem_loc = LOCALIZACAO_PRE  # maior dos dois lados da janela de localização
    margem_amp = gap + W
    margem = max(margem_loc, LOCALIZACAO_POST, margem_amp)
    lo = t[0] if search is None else max(t[0], search[0])
    hi = t[-1] if search is None else min(t[-1], search[1])
    cand = t[(t >= lo + margem) & (t <= hi - margem)]

    scored = []
    for tc in cand[::5]:  # grade grosseira (~0.1s), mesmo critério de desempenho da versão anterior
        d = _delta_localizacao(t, sig, tc, smooth)
        if np.isnan(d):
            continue
        if abs(d) >= min_amp:
            scored.append((tc, d))

    scored.sort(key=lambda x: -abs(x[1]))
    escolhidos_tc = []
    for tc, d in scored:
        if all(abs(tc - tc2) >= min_sep for tc2 in escolhidos_tc):
            escolhidos_tc.append(tc)
    escolhidos_tc.sort()

    escolhidos = []
    for tc in escolhidos_tc:
        delta_amp, na, nd = _delta_janela(t, sig, tc, gap, W, smooth)
        if not np.isnan(delta_amp):
            escolhidos.append((tc, delta_amp))
    return escolhidos


def parear_eventos(eventos_roll, eventos_pitch, tolerancia=10.0):
    """Associa cada evento de roll ao evento de pitch mais próximo no tempo,
    dentro de `tolerancia` segundos. Eventos sem par (em qualquer canal)
    entram como linha própria, com o outro canal em NaN.

    Retorna lista de dicts: {t, t_roll, t_pitch, roll, pitch, pareado}. `t` é
    o instante médio (só para ordenar/exibir a linha); `t_roll`/`t_pitch` são
    os instantes PRÓPRIOS de cada canal (NaN se o canal não tem evento nesta
    linha) — usar estes, não `t`, para remedir/reclassificar cada canal
    (docs/RASTREABILIDADE.md seção 7: medir um canal no instante do outro
    reintroduz o viés de âncora já diagnosticado ali).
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
            linhas.append(dict(t=(tr + tp) / 2, t_roll=tr, t_pitch=tp,
                               roll=dr, pitch=dp, pareado=True))
        else:
            linhas.append(dict(t=tr, t_roll=tr, t_pitch=np.nan,
                               roll=dr, pitch=np.nan, pareado=False))
    for i, (tp, dp) in enumerate(eventos_pitch):
        if i not in usados_pitch:
            linhas.append(dict(t=tp, t_roll=np.nan, t_pitch=tp,
                               roll=np.nan, pitch=dp, pareado=False))
    linhas.sort(key=lambda r: r["t"])
    return linhas
