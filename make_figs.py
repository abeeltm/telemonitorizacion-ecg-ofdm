import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy import signal
import ecgproc as E, cnn as C, torch
from smoke_test import beat_template, synthetic_ecg
from linksim import float_to_bits, bits_to_float
plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
rng = np.random.default_rng(3)

def box(ax, x, y, w, h, txt, fc="#e8f0fe", ec="#2b5fb4", fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs)
def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=10, lw=1.1, color="#333"))

# ---- 1. diagrama del sistema
fig, ax = plt.subplots(figsize=(8.6, 5.3)); ax.set_xlim(0, 8.6); ax.set_ylim(0, 5.3); ax.axis("off")
BW, GAP, X0 = 1.27, 0.14, 0.1
def row(y, items, h=1.15, fs=8.2):
    for i, (t, fc, ec) in enumerate(items):
        x = X0 + i * (BW + GAP)
        box(ax, x, y, BW, h, t, fc, ec, fs=fs)
        if i < len(items) - 1: arrow(ax, x + BW, y + h / 2, x + BW + GAP, y + h / 2)
BL = ("#e8f0fe", "#2b5fb4"); GR = ("#e6f6ea", "#2b8a3e"); RD = ("#fde2e2", "#c92a2a"); YL = ("#fff4d6", "#b8860b")
ax.text(8.55, 5.1, "TRANSMISOR (dispositivo del paciente)", fontweight="bold", color="#2b5fb4", ha="right", fontsize=8.5)
row(3.75, [("ECG\nMIT-BIH\n360 Hz",) + YL, ("Filtro\n0.5 Hz +\nnotch",) + BL, ("Detector\nQRS",) + BL, ("Ventana\n200 muestras\n(1 latido)",) + BL, ("Cuantizar\n11 bits\n2200 bits",) + BL])
ax.text(1.6, 3.3, "ENLACE OFDM (simulado)", fontweight="bold", color="#2b8a3e", fontsize=8.5)
xq = X0 + 4 * (BW + GAP) + BW / 2
ax.plot([xq, xq], [3.75, 3.2], color="#333", lw=1.1); ax.plot([xq, X0 + BW / 2], [3.2, 3.2], color="#333", lw=1.1); arrow(ax, X0 + BW / 2, 3.2, X0 + BW / 2, 3.07)
row(1.95, [("Codif.\nconv. K=7\n(opcional)",) + GR, ("Entrelazar\n(solo con\ncódigo)",) + GR, ("Mapeo\nBPSK/QPSK",) + GR, ("IFFT 64\n+ CP 16",) + GR, ("CANAL\nAWGN o\nRayleigh",) + RD, ("Quitar CP\n+ FFT 64",) + GR])
ax.text(1.6, 1.5, "RECEPTOR (servidor / médico)", fontweight="bold", color="#2b5fb4", fontsize=8.5)
xf = X0 + 5 * (BW + GAP) + BW / 2
ax.plot([xf, xf], [1.95, 1.75], color="#333", lw=1.1); ax.plot([xf, X0 + BW / 2], [1.75, 1.75], color="#333", lw=1.1); arrow(ax, X0 + BW / 2, 1.75, X0 + BW / 2, 1.32)
ax.text(4.5, 1.62, "Y = H·X + ruido", fontsize=7.5, ha="center", style="italic")
row(0.2, [("Ecualizar\n+ valores\nsuaves",) + BL, ("Desentrelazar\n+ Viterbi",) + BL, ("Bits a mV\n(11 bits)",) + BL, ("z-score\npor latido",) + BL, ("CNN 1D",) + BL, ("Clase\nN, S, V, F",) + YL])
plt.tight_layout(pad=0.3); plt.savefig("figs/fig_sistema.png", dpi=200); plt.close()

# ---- 2. PQRST ilustrativo
b = beat_template(0, 200, None); t = (np.arange(200) - E.PRE) / E.FS * 1000
fig, ax = plt.subplots(figsize=(6.2, 3)); ax.plot(t, b, "k", lw=1.5)
for name, tt, yy in (("P", -160, .2), ("Q", -30, -.3), ("R", 0, 1.2), ("S", 30, -.35), ("T", 220, .42)):
    ax.annotate(name, (tt, yy), ha="center", fontsize=11, fontweight="bold", color="#c92a2a")
ax.annotate("", xy=(-45, -.45), xytext=(45, -.45), arrowprops=dict(arrowstyle="<->", color="#2b5fb4")); ax.text(0, -.6, "complejo QRS", ha="center", color="#2b5fb4")
ax.set_xlabel("tiempo respecto al pico R (ms)"); ax.set_ylabel("mV (esquema)"); ax.set_title("Latido normal - esquema ILUSTRATIVO sintético", fontsize=9)
plt.tight_layout(); plt.savefig("figs/fig_pqrst.png", dpi=170); plt.close()

# ---- 3. preprocesado ilustrativo
x, r_true = synthetic_ecg(12, rng=np.random.default_rng(0)); xf = E.preprocess(x); det = E.detect_qrs(xf)
tt = np.arange(len(x)) / E.FS
fig, ax = plt.subplots(1, 3, figsize=(8.6, 2.7), gridspec_kw=dict(width_ratios=[1.3, 1.3, 1]))
ax[0].plot(tt, x, lw=.7); ax[0].set_title("Antes: deriva + 60 Hz + ruido", fontsize=8.5); ax[0].set_xlabel("s")
ax[1].plot(tt, xf, lw=.7); ax[1].plot(det / E.FS, xf[det], "rv", ms=4, label="picos R detectados"); ax[1].legend(fontsize=7, loc="upper right"); ax[1].set_title("Después: filtro + detector QRS", fontsize=8.5); ax[1].set_xlabel("s")
x6, _ = synthetic_ecg(60, rng=np.random.default_rng(0)); f, P = signal.welch(x6, E.FS, nperseg=2048); f2, P2 = signal.welch(E.preprocess(x6), E.FS, nperseg=2048)
ax[2].semilogy(f, P, label="antes"); ax[2].semilogy(f2, P2, label="después"); ax[2].set_xlim(0, 100); ax[2].set_xlabel("Hz"); ax[2].set_title("PSD (Welch)", fontsize=8); ax[2].legend(fontsize=7)
plt.tight_layout(); plt.savefig("figs/fig_preproc.png", dpi=170); plt.close()

# ---- 4. bits y errores
lsb = 10 / 2048
w = lsb * 2.0 ** np.arange(11)
beat = beat_template(0, 200, None).astype(np.float32)[None]
bits = float_to_bits(beat)
fig, ax = plt.subplots(1, 3, figsize=(8.6, 2.9))
ax[0].bar(range(11), w[::-1] * 1000 / 1000, color="#2b5fb4"); ax[0].set_yscale("log"); ax[0].set_xticks(range(11)); ax[0].set_xticklabels([f"b{10-i}" for i in range(11)], fontsize=7)
ax[0].set_ylabel("error si falla el bit (mV)"); ax[0].set_title("Peso de cada bit", fontsize=9); ax[0].axhline(1.1, color="#c92a2a", ls=":"); ax[0].text(10.4, 1.35, "pico R del ejemplo ~1.1 mV", fontsize=7, color="#c92a2a", ha="right")
tm = (np.arange(200) - E.PRE) / E.FS * 1000
for k, (pos, col) in enumerate(((10, "#c92a2a"), (6, "#e67700"), (2, "#2b8a3e"))):
    bb = bits.copy(); bb[0, 100 * 11 + (10 - pos)] ^= 1                  # error en la muestra 100 (R+10 muestras), bit 'pos'
    rx = bits_to_float(bb)[0]
    ax[1].plot(tm, rx + (2 - k) * 0, color=col, lw=.9, alpha=.9, label=f"error en b{pos} ({w[pos]:.3f} mV)")
ax[1].plot(tm, bits_to_float(bits)[0], "k", lw=1, label="sin error"); ax[1].legend(fontsize=6.5, loc="upper right"); ax[1].set_title("Un bit erróneo en una muestra", fontsize=9); ax[1].set_xlabel("ms")
bb = bits.copy(); bb[0, 100 * 11] ^= 1; rx = bits_to_float(bb)[0]
ax[2].plot(tm, C.zscore(bits_to_float(bits))[0], "k", lw=1, label="z-score sin error"); ax[2].plot(tm, C.zscore(rx[None])[0], color="#c92a2a", lw=1, label="z-score con error en MSB"); ax[2].legend(fontsize=7, loc="upper left"); ax[2].set_title("Tras normalizar por latido", fontsize=9); ax[2].set_xlabel("ms")
plt.tight_layout(); plt.savefig("figs/fig_bits.png", dpi=170); plt.close()

# ---- 5. P(latido con >=1 error)
ber = np.logspace(-7, -1, 200); fig, ax = plt.subplots(figsize=(5.4, 3.3))
ax.semilogx(ber, 1 - (1 - ber) ** 2200, lw=2); ax.set_xlabel("BER"); ax.set_ylabel("P(latido con al menos 1 bit erróneo)"); ax.grid(True, which="both", alpha=.3)
ax.set_title("Paquete de 2200 bits (200 muestras x 11 bits)", fontsize=9)
for bv in (1e-5, 1e-4, 1e-3):
    p = 1 - (1 - bv) ** 2200; ax.plot(bv, p, "ro"); ax.annotate(f"{p*100:.1f}%", (bv, p), textcoords="offset points", xytext=(5, -12), fontsize=8)
plt.tight_layout(); plt.savefig("figs/fig_pbeat.png", dpi=170); plt.close()

# ---- 6. OFDM: estructura + canal selectivo en frecuencia
fig, ax = plt.subplots(1, 2, figsize=(8.6, 2.9))
ax[0].add_patch(plt.Rectangle((0, 0), 16, 1, fc="#fde2e2", ec="k")); ax[0].add_patch(plt.Rectangle((16, 0), 64, 1, fc="#e8f0fe", ec="k"))
ax[0].add_patch(plt.Rectangle((64, 1.3), 16, .3, fc="#fde2e2", ec="k")); ax[0].annotate("", xy=(16, .5), xytext=(64, 1.3), arrowprops=dict(arrowstyle="->", ls="--"))
ax[0].text(8, .5, "CP\n16", ha="center", va="center"); ax[0].text(48, .5, "64 muestras útiles\n(salida de la IFFT)", ha="center", va="center")
ax[0].text(72, 1.75, "copia de las últimas 16", ha="center", fontsize=7); ax[0].set_xlim(-2, 82); ax[0].set_ylim(-.3, 2.1); ax[0].axis("off"); ax[0].set_title("Símbolo OFDM = 80 muestras", fontsize=9)
pdp = np.exp(-np.arange(4) / 1.5); pdp /= pdp.sum(); r = np.random.default_rng(5)
for k in range(3):
    h = (r.standard_normal(4) + 1j * r.standard_normal(4)) * np.sqrt(pdp / 2); H = np.fft.fft(h, 64)
    ax[1].plot(np.arange(64), 20 * np.log10(np.abs(H)), lw=1.2)
ax[1].axhline(0, color="gray", ls=":"); ax[1].set_xlabel("subportadora k"); ax[1].set_ylabel("|H_k| (dB)"); ax[1].set_title("Rayleigh de 4 caminos: 3 realizaciones", fontsize=9); ax[1].set_ylim(-30, 10)
plt.tight_layout(); plt.savefig("figs/fig_ofdm.png", dpi=170); plt.close()

# ---- 7. arquitectura CNN
m = C.ECGCNN(); npar = sum(p.numel() for p in m.parameters()); print("PARAMETROS CNN:", npar)
fig, ax = plt.subplots(figsize=(8.6, 2.6)); ax.set_xlim(0, 8.6); ax.set_ylim(0, 2.6); ax.axis("off")
layers = [("Entrada\n1 x 200", .85), ("Conv k=7\n16 filtros\nBN+ReLU\nPool 2\n16 x 100", 1.3), ("Conv k=5\n32 filtros\nBN+ReLU\nPool 2\n32 x 50", 1.3), ("Conv k=3\n64 filtros\nBN+ReLU\nPool 2\n64 x 25", 1.3), ("Flatten\n1600\nDropout", 1.0), ("Lineal 64\nReLU\nDropout", 1.05), ("Lineal 4\nsoftmax", .85)]
gap = (8.5 - sum(w for _, w in layers)) / (len(layers) - 1); x = 0.05
for i, (t, wd) in enumerate(layers):
    box(ax, x, .3, wd, 2.0, t, "#e8f0fe" if i not in (0, 6) else "#fff4d6", "#2b5fb4" if i not in (0, 6) else "#b8860b", fs=7.6)
    if i < len(layers) - 1: arrow(ax, x + wd, 1.3, x + wd + gap, 1.3)
    x += wd + gap
plt.tight_layout(pad=0.3); plt.savefig("figs/fig_cnn.png", dpi=200); plt.close()

# ---- 8. validacion del enlace (rehecha en formato de documento)
res = np.load("validate_link_results.npy", allow_pickle=True).item()
from linksim import ber_bpsk_awgn, ber_bpsk_rayleigh
ebn0 = np.arange(0, 16, 2); fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.3))
for a_, ch, th in zip(ax, ("awgn", "rayleigh"), (ber_bpsk_awgn, ber_bpsk_rayleigh)):
    e = np.linspace(0, 15, 80); a_.semilogy(e, th(e), "k-", lw=1.4, label="teoría BPSK sin cod.")
    for (c, mod, coded), v in res.items():
        if c != ch: continue
        v = np.where(np.array(v, float) > 0, v, np.nan)
        a_.semilogy(ebn0, v, "s-" if coded else "o--", ms=4, lw=1, label=f"{mod.upper()} {'con código' if coded else 'sin cod.'}")
    a_.set_title({"awgn": "AWGN", "rayleigh": "Rayleigh multitrayecto"}[ch], fontsize=9.5); a_.set_xlabel("Eb/N0 (dB)"); a_.set_ylabel("BER"); a_.set_ylim(1e-6, 1); a_.grid(True, which="both", alpha=.3); a_.legend(fontsize=6.8)
plt.tight_layout(pad=0.4); plt.savefig("figs/fig_validacion.png", dpi=200); plt.close()
