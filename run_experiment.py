"""
run_experiment.py - Experimento completo:  ECG -> CNN entrenada en DS1 -> enlace OFDM -> CNN en DS2.

Uso (con MIT-BIH ya descargado en ./mitdb):
    python run_experiment.py --data_dir mitdb --epochs 25
Para pruebas rapidas:   --n_cap 3000 --ebn0 0 4 8 12 16
"""
import argparse, json, os, time
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupShuffleSplit
import ecgproc as E, cnn as C
from linksim import OFDMLink, float_to_bits, bits_to_float, ber_bpsk_awgn, ber_bpsk_rayleigh

NB, VMAX = 11, 5.0

def quant(X):                                # cuantizacion ida-vuelta a 11 bits (sin canal)
    return bits_to_float(float_to_bits(X, NB, VMAX), NB, VMAX).astype(np.float32)

def through_link(X, link, ebn0, rng, chunk=250):
    """Transmite cada latido como un paquete; devuelve latidos recibidos y BER medida."""
    out, errs, tot = [], 0, 0
    for i in range(0, len(X), chunk):
        bits = float_to_bits(X[i:i + chunk], NB, VMAX)
        rx = link.transmit(bits, ebn0, rng)
        errs += int((rx != bits).sum()); tot += bits.size
        out.append(bits_to_float(rx, NB, VMAX))
    return np.concatenate(out).astype(np.float32), errs / tot

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default="mitdb")
    ap.add_argument("--cache", default="beats_cache")
    ap.add_argument("--out", default="resultados")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--n_cap", type=int, default=None, help="max latidos N en test (para ir rapido)")
    ap.add_argument("--ebn0", type=float, nargs="+", default=list(range(0, 21, 2)))
    ap.add_argument("--mod", default="bpsk", choices=["bpsk", "qpsk"])
    ap.add_argument("--tol", type=float, default=0.02, help="caida admisible de macro-F1 vs referencia")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rr", action="store_true", help="anadir 5 rasgos de intervalo RR como segunda entrada (clasificador + SVM)")
    ap.add_argument("--val_size", type=float, default=0.25, help="fraccion de PACIENTES de DS1 para validacion")
    ap.add_argument("--also_svm", action="store_true", help="comparar con PCA + SVM (Temas 3 y 6)")
    ap.add_argument("--synthetic", action="store_true", help="SOLO prueba de humo con datos sinteticos")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(a.seed)

    # ---------------- datos
    Ftr_all = Fte = None
    if a.synthetic:
        from smoke_test import synthetic_beats
        Xtr_all, ytr_all, gtr_all = synthetic_beats(3000, rng, groups=list(range(10)))
        Xte, yte, gte = synthetic_beats(600, rng, groups=list(range(100, 106)))
        if a.rr:                                          # RR sintetico: SOLO para probar la tuberia
            fake = lambda y: np.stack([np.where(y == 1, 0.5, 0.8), np.where(y == 1, 1.1, 0.8), np.where(y == 1, 0.65, 1.0),
                                       np.where(y == 1, 1.4, 1.0), np.full(len(y), 0.8)], 1).astype(np.float32) + rng.normal(0, 0.05, (len(y), 5)).astype(np.float32)
            Ftr_all, Fte = fake(ytr_all), fake(yte)
    elif a.rr:
        Xtr_all, ytr_all, gtr_all, Ftr_all = E.build_dataset(a.data_dir, E.DS1, a.cache + "_rr_ds1.npz", with_rr=True)
        Xte, yte, gte, Fte = E.build_dataset(a.data_dir, E.DS2, a.cache + "_rr_ds2.npz", with_rr=True)
    else:
        Xtr_all, ytr_all, gtr_all = E.build_dataset(a.data_dir, E.DS1, os.path.join(a.cache + "_ds1.npz"))
        Xte, yte, gte = E.build_dataset(a.data_dir, E.DS2, os.path.join(a.cache + "_ds2.npz"))
    print("MODO:", "forma del latido + intervalos RR" if a.rr else "solo forma del latido")
    print("DS1 (entrenamiento) por clase:", np.bincount(ytr_all, minlength=4))
    print("DS2 (test)          por clase:", np.bincount(yte, minlength=4))
    if a.n_cap:                                         # submuestreo SOLO de la clase N en test
        idxN = np.where(yte == 0)[0]; keepN = rng.choice(idxN, min(a.n_cap, len(idxN)), replace=False)
        sel = np.sort(np.concatenate([keepN, np.where(yte != 0)[0]]))
        Xte, yte, gte = Xte[sel], yte[sel], gte[sel]
        if a.rr: Fte = Fte[sel]
        print("OJO: test con N submuestreado -> usar recall/balanced-acc, no PPV/accuracy global")

    # ---------------- entrenamiento (DS1 se separa por PACIENTE en train/val)
    gss = GroupShuffleSplit(n_splits=1, test_size=a.val_size, random_state=a.seed)
    itr, iva = next(gss.split(Xtr_all, ytr_all, gtr_all))
    Xtr, ytr, Xva, yva = quant(Xtr_all[itr]), ytr_all[itr], quant(Xtr_all[iva]), ytr_all[iva]
    Ftr, Fva = (Ftr_all[itr], Ftr_all[iva]) if a.rr else (None, None)
    print("pacientes de validacion:", sorted(set(gtr_all[iva].tolist())))
    print("train por clase:", np.bincount(ytr, minlength=4), " val por clase:", np.bincount(yva, minlength=4))
    model, best = C.train(Xtr, ytr, Xva, yva, rrtr=Ftr, rrva=Fva, epochs=a.epochs, seed=a.seed)
    import torch; torch.save(model.state_dict(), os.path.join(a.out, "cnn.pt"))

    svm_pred = None
    if a.also_svm:
        from sklearn.decomposition import PCA
        from sklearn.svm import SVC
        cap = 2000                                   # submuestreo por clase para que el SVM entrene rapido
        sel = np.concatenate([rng.choice(np.where(ytr == k)[0], min(cap, (ytr == k).sum()), replace=False) for k in range(4)])
        pca = PCA(n_components=15, random_state=a.seed).fit(C.zscore(Xtr[sel]))
        mu, sd = (Ftr[sel].mean(0), Ftr[sel].std(0) + 1e-6) if a.rr else (None, None)
        feats = lambda X, F: np.hstack([pca.transform(C.zscore(X))] + ([(F - mu) / sd] if a.rr else []))
        svm = SVC(kernel="rbf", C=10, gamma="scale", class_weight="balanced").fit(feats(Xtr[sel], Ftr[sel] if a.rr else None), ytr[sel])
        print("SVM entrenado. Varianza explicada por 15 PCs:", round(float(pca.explained_variance_ratio_.sum()), 3))
        svm_pred = lambda X: svm.predict(feats(X, Fte))   # Fte no cambia al pasar por el enlace (ver nota RR)

    # ---------------- referencia sin canal (solo cuantizacion)
    Xq = quant(Xte)
    pref = C.predict(model, Xq, Fte)
    ref = C.metrics(yte, pref)
    print(f"REFERENCIA (sin canal) acc={ref['acc']:.3f} balAcc={ref['bal_acc']:.3f} macroF1={ref['macro_f1']:.3f}")
    print("  recall N,S,V,F =", [round(x, 2) for x in ref["recall"]], " PPV =", [round(x, 2) for x in ref["ppv"]])
    ref_svm = C.metrics(yte, svm_pred(Xq)) if svm_pred else None
    if ref_svm: print(f"REFERENCIA SVM (sin canal) macroF1={ref_svm['macro_f1']:.3f}  recall={[round(x, 2) for x in ref_svm['recall']]}")
    print("Sensibilidad por registro de DS2 (solo clases con >=20 latidos en el registro):")
    for g_ in sorted(set(gte.tolist())):
        m_ = gte == g_; txt = []
        for k, nm in ((1, "S"), (2, "V"), (3, "F")):
            n_ = int(((yte == k) & m_).sum())
            if n_ >= 20: txt.append(f"{nm}: {((pref == k) & (yte == k) & m_).sum() / n_:.2f} (de {n_})")
        if txt: print(f"  registro {g_}: " + "   ".join(txt))

    # ---------------- barrido del enlace
    rows = []
    for ch in ("awgn", "rayleigh"):
        for coded in (False, True):
            link = OFDMLink(mod=a.mod, coded=coded, channel=ch)
            for e in a.ebn0:
                t0 = time.time()
                Xrx, ber = through_link(Xte, link, e, rng)
                m = C.metrics(yte, C.predict(model, Xrx, Fte))
                snr_ecg = 10 * np.log10((Xq ** 2).sum() / max(((Xq - Xrx) ** 2).sum(), 1e-12))
                extra = {}
                if svm_pred:
                    ms = C.metrics(yte, svm_pred(Xrx)); extra = dict(svm_macro_f1=ms["macro_f1"], svm_bal_acc=ms["bal_acc"])
                rows.append(dict(channel=ch, coded=coded, ebn0=e, ber=ber, snr_ecg_db=float(snr_ecg), **m, **extra))
                print(f"{ch:8s} {'conv' if coded else 'sin '} Eb/N0={e:4.1f} dB  BER={ber:.2e}  "
                      f"acc={m['acc']:.3f} balAcc={m['bal_acc']:.3f} F1m={m['macro_f1']:.3f}  ({time.time()-t0:.0f}s)")
    json.dump(dict(reference=ref, reference_svm=ref_svm, rows=rows, args=vars(a)), open(os.path.join(a.out, "resultados.json"), "w"), indent=1)

    # ---------------- figuras
    ebn0 = np.array(a.ebn0)
    def series(ch, coded, key):
        r = [x for x in rows if x["channel"] == ch and x["coded"] == coded]
        return np.array([x[key] for x in r])
    styles = {(False): "o--", (True): "s-"}
    # Fig 1: BER vs Eb/N0 (validacion + resultado)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for i, ch in enumerate(("awgn", "rayleigh")):
        e = np.linspace(0, 20, 80)
        ax[i].semilogy(e, (ber_bpsk_awgn(e) if ch == "awgn" else ber_bpsk_rayleigh(e)), "k-", label="teoria sin cod.")
        for c in (False, True):
            ax[i].semilogy(ebn0, np.maximum(series(ch, c, "ber"), 1e-7), styles[c], label="conv. 1/2 K=7" if c else "sin codificar")
        ax[i].set_title(ch.upper()); ax[i].set_xlabel("Eb/N0 (dB)"); ax[i].set_ylabel("BER"); ax[i].set_ylim(1e-6, 1); ax[i].grid(True, which="both", alpha=.3); ax[i].legend()
    plt.tight_layout(); plt.savefig(os.path.join(a.out, "fig1_ber_vs_ebn0.png"), dpi=150); plt.close()
    # Fig 2: macro-F1 vs Eb/N0
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for i, ch in enumerate(("awgn", "rayleigh")):
        for c in (False, True):
            ax[i].plot(ebn0, series(ch, c, "macro_f1"), styles[c], label="CNN " + ("conv." if c else "sin cod."))
            if svm_pred: ax[i].plot(ebn0, series(ch, c, "svm_macro_f1"), styles[c], alpha=.45, lw=1, label="PCA+SVM " + ("conv." if c else "sin cod."))
        ax[i].axhline(ref["macro_f1"], color="gray", ls=":", label="sin canal (ref.)")
        ax[i].axhline(ref["macro_f1"] - a.tol, color="red", ls=":", label=f"umbral ref-{a.tol}")
        ax[i].set_title(ch.upper()); ax[i].set_xlabel("Eb/N0 (dB)"); ax[i].set_ylabel("macro-F1"); ax[i].grid(alpha=.3); ax[i].legend()
    plt.tight_layout(); plt.savefig(os.path.join(a.out, "fig2_f1_vs_ebn0.png"), dpi=150); plt.close()
    # Fig 3: macro-F1 vs BER (la figura clave del proyecto)
    fig, ax = plt.subplots(figsize=(6, 4.2))
    for ch, mk in (("awgn", "o"), ("rayleigh", "^")):
        for c in (False, True):
            ber = np.maximum(series(ch, c, "ber"), 1e-7)
            ax.semilogx(ber, series(ch, c, "macro_f1"), mk + ("-" if c else "--"), label=f"{ch} {'conv' if c else 'sin cod.'}")
    ax.axhline(ref["macro_f1"] - a.tol, color="red", ls=":"); ax.set_xlabel("BER del enlace"); ax.set_ylabel("macro-F1"); ax.grid(True, which="both", alpha=.3); ax.legend(fontsize=8)
    plt.tight_layout(); plt.savefig(os.path.join(a.out, "fig3_f1_vs_ber.png"), dpi=150); plt.close()
    # umbral de fiabilidad
    print("\nUMBRAL DE FIABILIDAD (primer Eb/N0 donde macro-F1 >= ref - tol y se mantiene):")
    for ch in ("awgn", "rayleigh"):
        for c in (False, True):
            f1 = series(ch, c, "macro_f1"); ok = f1 >= ref["macro_f1"] - a.tol
            thr = next((ebn0[i] for i in range(len(ok)) if ok[i:].all()), None)
            print(f"  {ch:8s} {'conv' if c else 'sin cod.'}: {thr if thr is not None else 'no se alcanza en el rango'} dB")

if __name__ == "__main__":
    main()
