"""Agrega varias corridas de run_experiment.py (una por semilla) en una tabla y una figura con media +- desviacion.

Uso:  python aggregate_results.py res_final_s0 res_final_s1 res_final_s2 --out results/final [--tol 0.02]
Cada carpeta debe contener resultados.json (salida de run_experiment.py con los MISMOS argumentos salvo --seed/--out).
Escribe en --out: resumen.md (tablas), fig_f1_vs_ebn0_media.png y fig_f1_vs_ber_media.png.
Umbral de fiabilidad = menor Eb/N0 desde el cual el macro-F1 de la CNN se mantiene >= referencia - tol (igual que run_experiment.py);
se calcula por semilla y se informa su media y su rango."""
import argparse, json, os
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("dirs", nargs="+"); ap.add_argument("--out", default="results/final"); ap.add_argument("--tol", type=float, default=0.02)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
R = [json.load(open(os.path.join(d, "resultados.json"))) for d in a.dirs]
cases = [("awgn", False), ("awgn", True), ("rayleigh", False), ("rayleigh", True)]
name = lambda ch, c: f"{'AWGN' if ch == 'awgn' else 'Rayleigh'} {'con codigo' if c else 'sin codigo'}"

def series(r, ch, c, key):
    pts = sorted([x for x in r["rows"] if x["channel"] == ch and x["coded"] == c], key=lambda x: x["ebn0"])
    return np.array([x["ebn0"] for x in pts]), np.array([x[key] for x in pts], float)

def threshold(r, ch, c):
    e, f = series(r, ch, c, "macro_f1"); ok = f >= r["reference"]["macro_f1"] - a.tol
    return next((e[i] for i in range(len(e)) if ok[i:].all()), None)

ref = np.array([r["reference"]["macro_f1"] for r in R]); refs = np.array([r["reference_svm"]["macro_f1"] for r in R]) if R[0].get("reference_svm") else None
L = [f"# Resumen de {len(R)} corrida(s): {', '.join(a.dirs)}", "",
     f"Referencia sin canal, macro-F1 de la CNN: {ref.mean():.3f} +- {ref.std():.3f} (por semilla: {np.round(ref, 3).tolist()})"]
if refs is not None: L.append(f"Referencia sin canal, macro-F1 de PCA+SVM: {refs.mean():.3f} +- {refs.std():.3f}")
L += ["", f"## Umbral de fiabilidad (tol = {a.tol}) por semilla", "", "| Caso | Eb/N0 umbral por semilla (dB) |", "|---|---|"]
for ch, c in cases:
    th = [threshold(r, ch, c) for r in R]
    L.append(f"| {name(ch, c)} | {', '.join('no se alcanza' if t is None else f'{t:g}' for t in th)} |")
L += ["", "## macro-F1 de la CNN (media +- desv.) y BER media por Eb/N0", ""]
for ch, c in cases:
    e, _ = series(R[0], ch, c, "macro_f1")
    F = np.stack([series(r, ch, c, "macro_f1")[1] for r in R]); Bk = np.stack([series(r, ch, c, "ber")[1] for r in R])
    L += [f"### {name(ch, c)}", "", "| Eb/N0 (dB) | BER media | macro-F1 media +- desv. |", "|---|---|---|"]
    L += [f"| {e[i]:g} | {Bk[:, i].mean():.2e} | {F[:, i].mean():.3f} +- {F[:, i].std():.3f} |" for i in range(len(e))] + [""]
open(os.path.join(a.out, "resumen.md"), "w", encoding="utf-8").write("\n".join(L))

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True); fig2, ax2 = plt.subplots(figsize=(6, 4.2))
sty = {("awgn", False): "C0o--", ("awgn", True): "C1o-", ("rayleigh", False): "C2^--", ("rayleigh", True): "C3^-"}
for ch, c in cases:
    e, _ = series(R[0], ch, c, "macro_f1")
    F = np.stack([series(r, ch, c, "macro_f1")[1] for r in R]); Bk = np.stack([series(r, ch, c, "ber")[1] for r in R])
    i = 0 if ch == "awgn" else 1
    ax[i].errorbar(e, F.mean(0), F.std(0), fmt=sty[(ch, c)], capsize=2, label=name(ch, c), ms=4)
    m = Bk.mean(0) > 0
    ax2.errorbar(np.where(Bk.mean(0) > 0, Bk.mean(0), 1e-7), F.mean(0), F.std(0), fmt=sty[(ch, c)], capsize=2, label=name(ch, c), ms=4)
for i, t in enumerate(("AWGN", "Rayleigh multitrayecto")):
    ax[i].axhline(ref.mean() - a.tol, color="red", ls=":", label="referencia - tol"); ax[i].set_title(t); ax[i].set_xlabel("Eb/N0 (dB)"); ax[i].grid(alpha=.3); ax[i].legend(fontsize=7)
ax[0].set_ylabel("macro-F1 (CNN)"); fig.tight_layout(); fig.savefig(os.path.join(a.out, "fig_f1_vs_ebn0_media.png"), dpi=170)
ax2.axhline(ref.mean() - a.tol, color="red", ls=":"); ax2.set_xscale("log"); ax2.set_xlabel("BER del enlace (0 se dibuja en 1e-7)"); ax2.set_ylabel("macro-F1 (CNN)"); ax2.grid(alpha=.3, which="both"); ax2.legend(fontsize=7)
fig2.tight_layout(); fig2.savefig(os.path.join(a.out, "fig_f1_vs_ber_media.png"), dpi=170)
print("Escrito en", a.out)
