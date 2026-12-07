"""
smoke_test.py - Prueba de HUMO con datos SINTETICOS. Comprueba que el codigo funciona de principio a fin
(lectura WFDB, filtrado, detector QRS, CNN, enlace). NO son datos reales: NO se pueden citar resultados de aqui.
"""
import os, shutil, sys, numpy as np
import ecgproc as E

def _gauss(t, mu, s, a):
    return a * np.exp(-0.5 * ((t - mu) / s) ** 2)

def beat_template(kind, n=200, rng=None):
    t = np.arange(n) / E.FS; r = E.PRE / E.FS
    j = (lambda s: rng.normal(0, s)) if rng is not None else (lambda s: 0.0)
    if kind == 0:   # normal: P, QRS estrecho, T
        return _gauss(t, r-.16, .025, .12+j(.02)) - _gauss(t, r-.03, .010, .12) + _gauss(t, r, .012, 1.1+j(.1)) - _gauss(t, r+.03, .010, .2) + _gauss(t, r+.22, .045, .3+j(.04))
    if kind == 1:   # supraventricular: como normal, P ausente/invertida y algo mas estrecho
        return -_gauss(t, r-.12, .02, .06) + _gauss(t, r, .011, 1.0+j(.1)) - _gauss(t, r+.03, .010, .15) + _gauss(t, r+.2, .04, .25+j(.04))
    if kind == 2:   # ventricular: QRS ancho, grande, onda T invertida
        return _gauss(t, r, .035, 1.6+j(.15)) - _gauss(t, r+.05, .03, .5) - _gauss(t, r+.26, .06, .5+j(.05))
    # fusion: mezcla
    return .5 * (beat_template(0, n, rng) + beat_template(2, n, rng))

def synthetic_beats(n, rng, groups):
    probs = np.array([.70, .10, .15, .05])
    y = rng.choice(4, n, p=probs)
    g = rng.choice(groups, n)
    X = np.stack([beat_template(k, 200, rng) + rng.normal(0, .02, 200) for k in y]).astype(np.float32)
    return X, y.astype(np.int64), g

def synthetic_ecg(dur=60, hr=75, rng=None):
    rng = rng or np.random.default_rng(0)
    fs = E.FS; n = dur * fs; x = np.zeros(n); r_idx = []
    t = 0.5
    while t < dur - 1:
        r = int(t * fs); r_idx.append(r)
        b = beat_template(0, 200, rng); a, z = r - E.PRE, r + E.POST
        if a >= 0 and z <= n: x[a:z] += b
        t += 60 / hr * rng.uniform(.9, 1.1)
    tt = np.arange(n) / fs
    x += .6 * np.sin(2*np.pi*.25*tt) + .1 * np.sin(2*np.pi*60*tt) + rng.normal(0, .03, n)   # linea base + red 60 Hz + ruido
    return x, np.array(r_idx)

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    # 1) preprocesado + detector QRS sobre ECG sintetico con linea base y 60 Hz
    x, r_true = synthetic_ecg(60, rng=rng)
    xf = E.preprocess(x)
    det = E.detect_qrs(xf)
    tp, fp, fn, se, ppv = E.match_detections(det, r_true)
    print(f"[QRS] latidos reales={len(r_true)} detectados={len(det)}  TP={tp} FP={fp} FN={fn}  Se={se:.3f} PPV={ppv:.3f}")
    # potencia de linea base y red antes/despues
    from scipy import signal
    f, P = signal.welch(x, E.FS, nperseg=2048); f2, P2 = signal.welch(xf, E.FS, nperseg=2048)
    for f0 in (.25, 60.):
        k = np.argmin(abs(f - f0)); print(f"[PSD] {f0:5.2f} Hz: antes {10*np.log10(P[k]):.1f} dB  despues {10*np.log10(P2[k]):.1f} dB")
    # 2) lectura WFDB real de un registro escrito por nosotros (prueba del cargador)
    import wfdb
    os.makedirs("fake_mitdb", exist_ok=True)
    wfdb.wrsamp("999", fs=E.FS, units=["mV"], sig_name=["MLII"], p_signal=x[:, None], fmt=["212"], write_dir="fake_mitdb", adc_gain=[200], baseline=[1024])
    syms = ["N"] * len(r_true); syms[10] = "V"; syms[20] = "A"
    wfdb.wrann("999", "atr", sample=r_true, symbol=syms, write_dir="fake_mitdb", fs=E.FS)
    X, y, _, r_ref = E.load_record("fake_mitdb", 999)
    print(f"[WFDB] latidos leidos={len(y)}, por clase={np.bincount(y, minlength=4)}, forma={X.shape}")
    X3, y3, _, _, F3 = E.load_record("fake_mitdb", 999, return_rr=True)
    print(f"[RR] rasgos RR por latido: forma={F3.shape}, RR medio={F3[:, 0].mean():.2f} s")
    assert F3.shape == (len(y3), 5) and len(y3) == len(X3)
    X2, y2, _, _ = E.load_record("fake_mitdb", 999, use_detector=True)
    print(f"[WFDB+detector] latidos={len(y2)}, por clase={np.bincount(y2, minlength=4)}")
    shutil.rmtree("fake_mitdb")
