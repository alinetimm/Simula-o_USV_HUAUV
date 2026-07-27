import sys, os, datetime
import numpy as np
from scipy.ndimage import uniform_filter1d
from pymavlink import DFReader

REPO = "/home/aline/Desktop/Validações/Validacao_USV"
LOGS = ["00000178.BIN", "00000179.BIN", "00000180.BIN", "00000181.BIN", "00000182.BIN", "00000183.BIN"]

GPS_EPOCH = datetime.datetime(1980, 1, 6, tzinfo=datetime.timezone.utc)

def gps_to_utc(gwk, gms):
    return GPS_EPOCH + datetime.timedelta(weeks=int(gwk), milliseconds=int(gms))

# Exact detect_event() copied verbatim from Overlay_SimVsExp.py
def detect_event(t, sig, search=None, pre=8.0, post=5.0, gap=1.0, smooth=25):
    s = uniform_filter1d(sig, smooth)
    lo = t[0] if search is None else max(t[0], search[0])
    hi = t[-1] if search is None else min(t[-1], search[1])
    cand = t[(t >= lo+pre) & (t <= hi-post)]
    best_t, best_d = None, 0.0
    for tc in cand[::5]:
        mb = (t >= tc-pre) & (t < tc-gap)
        ma = (t >  tc+gap) & (t <= tc+post)
        if mb.sum() < 5 or ma.sum() < 5:
            continue
        d = np.median(s[ma]) - np.median(s[mb])
        if abs(d) > abs(best_d):
            best_d, best_t = d, tc
    if best_t is None:
        raise RuntimeError("detect_event: nenhum candidato valido")
    return best_t, best_d

def sustained_check(t, sig, te, pre=8.0, post=20.0, gap=1.0):
    """Confirma que o degrau em te se sustenta (nao e so um spike): compara
    nivel logo apos (te+gap, te+post*0.3) com nivel bem depois (te+post*0.7, te+post)."""
    m_near = (t > te+gap) & (t <= te+post*0.3)
    m_far  = (t > te+post*0.7) & (t <= te+post)
    if m_near.sum() < 5 or m_far.sum() < 5:
        return None
    return np.median(sig[m_near]), np.median(sig[m_far])

for logname in LOGS:
    path = os.path.join(REPO, logname)
    print(f"\n{'='*70}\n{logname}\n{'='*70}")
    log = DFReader.DFReader_binary(path)
    att = []
    gps = []
    msg_counts = {}
    t0 = t1 = None
    while True:
        m = log.recv_msg()
        if m is None:
            break
        ty = m.get_type()
        msg_counts[ty] = msg_counts.get(ty, 0) + 1
        if ty == 'ATT':
            att.append([m.TimeUS/1e6, m.Roll, m.Pitch])
        elif ty == 'GPS' and getattr(m, 'I', 0) == 0:
            gps.append([m.TimeUS/1e6, getattr(m, 'GWk', None), getattr(m, 'GMS', None),
                        getattr(m, 'Lat', None), getattr(m, 'Lng', None), getattr(m, 'Status', None)])

    att = np.array(att)
    if len(att) == 0:
        print("  [SEM MENSAGENS ATT]")
        continue
    tb = att[:, 0]
    dur = tb[-1] - tb[0]
    print(f"  Duracao (boot): {tb[0]:.1f}s -> {tb[-1]:.1f}s  ({dur:.1f}s = {dur/60:.1f} min)")
    print(f"  Tipos de mensagem ({len(msg_counts)}):")
    for k in sorted(msg_counts):
        print(f"    {k:8s} n={msg_counts[k]}")

    # GPS-derived date/time + first fix coords
    gps_valid = [g for g in gps if g[1] not in (None, 0) and g[5] is not None and g[5] >= 3]
    if gps_valid:
        g0 = gps_valid[0]
        utc = gps_to_utc(g0[1], g0[2])
        print(f"  Primeiro fix GPS 3D: boot={g0[0]:.1f}s  GWk={g0[1]} GMS={g0[2]}  "
              f"-> UTC={utc.isoformat()}  Lat={g0[3]/1e7:.7f} Lng={g0[4]/1e7:.7f} Status={g0[5]}")
    elif gps:
        g0 = gps[0]
        print(f"  GPS presente mas sem fix 3D valido no log. Primeira msg GPS: "
              f"boot={g0[0]:.1f}s GWk={g0[1]} GMS={g0[2]} Lat={g0[3]} Lng={g0[4]} Status={g0[5]}")
    else:
        print("  [SEM MENSAGENS GPS]")

    # detect_event on full roll signal (same detector as Overlay_SimVsExp.py)
    try:
        t_ev, d_ev = detect_event(tb, att[:, 1])
        chk = sustained_check(tb, att[:, 1], t_ev)
        print(f"  detect_event(roll) global: t={t_ev:.1f}s  delta={d_ev:+.2f} deg")
        if chk:
            near, far = chk
            print(f"    nivel logo apos vs bem depois: {near:+.2f} vs {far:+.2f} deg "
                  f"(sustentado se proximos)")
        is_pouso_like = d_ev > 0.5  # roll sobe (convencao deste log: pouso => roll positivo)
        is_decolagem_like = d_ev < -0.5
        print(f"    compativel com DEGRAU DE POUSO (subida sustentada)? {'SIM' if is_pouso_like else 'NAO'}")
        print(f"    compativel com DEGRAU INVERSO (decolagem)?          {'SIM' if is_decolagem_like else 'NAO'}")
    except RuntimeError as e:
        print(f"  detect_event: FALHOU ({e})")

    # Look for a SECOND event of opposite sign, far from the first, to check for
    # a takeoff-like inverse step elsewhere in the same log.
    try:
        t_ev1, d_ev1 = detect_event(tb, att[:, 1])
        margin = 15.0
        mask_excl = (tb < t_ev1 - margin) | (tb > t_ev1 + margin)
        if mask_excl.sum() > 50:
            t_sub = tb[mask_excl]; sig_sub = att[mask_excl, 1]
            t_ev2, d_ev2 = detect_event(t_sub, sig_sub)
            print(f"  2o evento (fora de +-{margin}s do 1o): t={t_ev2:.1f}s delta={d_ev2:+.2f} deg "
                  f"{'[OPOSTO ao 1o -> compat. c/ decolagem]' if np.sign(d_ev2) != np.sign(d_ev1) and abs(d_ev2) > 0.5 else ''}")
    except Exception as e:
        print(f"  2o evento: n/a ({e})")
