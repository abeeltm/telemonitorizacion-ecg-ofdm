"""Valida el enlace contra la teoria: BER simulada vs formulas cerradas (BPSK).
Este script NO necesita MIT-BIH: usa bits aleatorios. Sirve de 'prueba de que el simulador esta bien'."""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from linksim import OFDMLink, ber_bpsk_awgn, ber_bpsk_rayleigh

rng = np.random.default_rng(0)
ebn0 = np.arange(0, 16, 2)
nbits = 2200            # un 'latido' = 200 muestras x 11 bits
def run(link, nb, ebn0_db):
    errs = tot = 0
    while tot < 3e6 and (errs < 400 or tot < 2e5):
        bits = rng.integers(0, 2, (nb, nbits), dtype=np.uint8)
        rx = link.transmit(bits, ebn0_db, rng)
        errs += int((rx != bits).sum()); tot += bits.size
    return errs / tot

res = {}
for ch in ("awgn", "rayleigh"):
    for mod in ("bpsk", "qpsk"):
        for coded in (False, True):
            link = OFDMLink(mod=mod, coded=coded, channel=ch)
            nb = 100 if coded else 200
            pts = []
            for e in ebn0:
                if coded and e > 8 and ch == "awgn":
                    pts.append(np.nan); continue   # BER < 1e-6: no medible rapido
                pts.append(run(link, nb, e))
            res[(ch, mod, coded)] = np.array(pts)
            print(ch, mod, "coded" if coded else "uncoded", np.array2string(np.array(pts), precision=2, floatmode="maxprec"))
np.save("validate_link_results.npy", res, allow_pickle=True)

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
th = {"awgn": ber_bpsk_awgn, "rayleigh": ber_bpsk_rayleigh}
for a, ch in zip(ax, ("awgn", "rayleigh")):
    e = np.linspace(0, 15, 60)
    a.semilogy(e, th[ch](e), "k-", label="teoria BPSK sin codificar")
    for (c, mod, coded), v in res.items():
        if c != ch: continue
        a.semilogy(ebn0, v, "o--" if not coded else "s-", label=f"{mod} {'conv' if coded else 'sin cod.'}")
    a.set_title(ch.upper()); a.set_xlabel("Eb/N0 (dB)"); a.set_ylabel("BER"); a.set_ylim(1e-6, 1); a.grid(True, which="both", alpha=.3); a.legend(fontsize=7)
plt.tight_layout(); plt.savefig("validacion_enlace.png", dpi=150)
