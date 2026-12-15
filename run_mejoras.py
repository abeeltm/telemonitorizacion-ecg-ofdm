"""
run_mejoras.py - Evalua las dos mejoras (mejoras.py) con la CNN YA ENTRENADA de una corrida final.

Uso (despues de run_final):
    python run_mejoras.py --dir results/final/s0 [--data_dir mitdb] [--n_prot 4] [--umbral 0.5]
Lee <dir>/resultados.json (argumentos y referencia) y <dir>/cnn.pt; escribe <dir>/mejoras.json.

Para cada canal (AWGN, Rayleigh) y cada Eb/N0 de la corrida final evalua cuatro esquemas:
    sin_codigo          enlace sin codificar (igual que la corrida base, otra realizacion de ruido)
    sin_codigo+mitig    lo mismo + mitigacion en el receptor antes del z-score
    uep                 proteccion desigual: codigo convolucional solo en los n_prot bits altos
    uep+mitig           UEP + mitigacion
Usa EXACTAMENTE el mismo conjunto de test que la corrida (misma semilla para el submuestreo de N)
y comprueba que la referencia sin canal coincide con la guardada en resultados.json.
"""
import argparse, json, os, time
import numpy as np
import ecgproc as E
from linksim import OFDMLink, float_to_bits, bits_to_float
from mejoras import UEPLink, mitigar, frac_corregidas

NB, VMAX = 11, 5.0
quant = lambda X: bits_to_float(float_to_bits(X, NB, VMAX), NB, VMAX).astype(np.float32)


def through_link(X, link, ebn0, rng, chunk=250):
    out, errs, tot = [], 0, 0
    for i in range(0, len(X), chunk):
        bits = float_to_bits(X[i:i + chunk], NB, VMAX)
        rx = link.transmit(bits, ebn0, rng)
        errs += int((rx != bits).sum()); tot += bits.size
        out.append(bits_to_float(rx, NB, VMAX))
    return np.concatenate(out).astype(np.float32), errs / tot


def cargar_modelo(path):
    import torch, cnn as C
    model = C.ECGCNN(n_rr=5)
    model.load_state_dict(torch.load(path, map_location="cpu"))
    model.eval()
    return lambda X, F: C.predict(model, X, F)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="carpeta de una corrida final (con resultados.json y cnn.pt)")
    ap.add_argument("--data_dir", default="mitdb")
    ap.add_argument("--n_prot", type=int, default=4, help="bits altos protegidos con el codigo (UEP)")
    ap.add_argument("--umbral", type=float, default=0.5, help="umbral de la mitigacion (mV)")
    a = ap.parse_args(argv)
    from cnn import metrics

    R = json.load(open(os.path.join(a.dir, "resultados.json")))
    A = R["args"]; seed = A["seed"]
    assert A["rr"], "run_mejoras espera una corrida con --rr"
    X, y, g, F = E.build_dataset(a.data_dir, E.DS2, A["cache"] + "_rr_ds2.npz", with_rr=True)
    rng = np.random.default_rng(seed)
    if A["n_cap"]:                                     # mismo submuestreo de N que run_experiment.py
        idxN = np.where(y == 0)[0]; keepN = rng.choice(idxN, min(A["n_cap"], len(idxN)), replace=False)
        sel = np.sort(np.concatenate([keepN, np.where(y != 0)[0]]))
        X, y, g, F = X[sel], y[sel], g[sel], F[sel]
    print(f"Semilla {seed}: test con {len(y)} latidos, por clase N,S,V,F = {np.bincount(y, minlength=4).tolist()}")

    pred = cargar_modelo(os.path.join(a.dir, "cnn.pt"))
    mtr = lambda Z: metrics(y, pred(Z, F))
    Xq = quant(X)
    ref = mtr(Xq)
    dif = abs(ref["macro_f1"] - R["reference"]["macro_f1"])
    print(f"Referencia sin canal: macro-F1 = {ref['macro_f1']:.4f} (guardada: {R['reference']['macro_f1']:.4f})  "
          + ("OK, mismo test y mismo modelo" if dif < 1e-6 else "AVISO: no coincide"))
    ref_mit = mtr(mitigar(Xq, a.umbral))
    frac = frac_corregidas(Xq, a.umbral)
    print(f"Referencia con mitigacion: macro-F1 = {ref_mit['macro_f1']:.4f}  (muestras modificadas en el ECG limpio: {frac*100:.3f} %)")

    rng_c = np.random.default_rng(1000 + seed)
    rows = []
    for ch in ("awgn", "rayleigh"):
        base = OFDMLink(mod=A["mod"], coded=False, channel=ch)
        uep = UEPLink(n_prot=a.n_prot, mod=A["mod"], channel=ch)
        for e in A["ebn0"]:
            t0 = time.time()
            Xb, ber_b = through_link(X, base, e, rng_c)
            Xu, ber_u = through_link(X, uep, e, rng_c)
            for esq, Z, ber in (("sin_codigo", Xb, ber_b), ("sin_codigo+mitig", mitigar(Xb, a.umbral), ber_b),
                                ("uep", Xu, ber_u), ("uep+mitig", mitigar(Xu, a.umbral), ber_u)):
                m = mtr(Z)
                rows.append(dict(channel=ch, esquema=esq, ebn0=e, ber=ber, **m))
            f = {r["esquema"]: r["macro_f1"] for r in rows[-4:]}
            print(f"{ch:8s} Eb/N0={e:4.1f} dB  BER sin cod={ber_b:.2e} UEP={ber_u:.2e}  F1m: sin cod={f['sin_codigo']:.3f} "
                  f"+mitig={f['sin_codigo+mitig']:.3f}  UEP={f['uep']:.3f} +mitig={f['uep+mitig']:.3f}  ({time.time()-t0:.0f}s)")
    out = dict(seed=seed, n_prot=a.n_prot, umbral_mv=a.umbral, bits_canal=dict(sin_codigo=2200, uep=UEPLink(n_prot=a.n_prot).n_ch, codigo=4412),
               reference=ref, reference_mitig=ref_mit, frac_mitig_limpio=frac, rows=rows)
    json.dump(out, open(os.path.join(a.dir, "mejoras.json"), "w"), indent=1)
    print("Escrito", os.path.join(a.dir, "mejoras.json"))


if __name__ == "__main__":
    main()
