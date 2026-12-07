"""
ecgproc.py - Parte biomedica: lectura MIT-BIH, preprocesado, deteccion QRS, segmentacion y etiquetas AAMI.

Hechos verificados (PhysioNet / literatura):
  * MIT-BIH: 48 registros de ~30 min, 47 sujetos, 360 Hz, 11 bits sobre 10 mV, 2 canales.
  * Interferencia de red en MIT-BIH: 60 Hz (EEUU). En los registros digitalizados a doble velocidad
    aparece en 30 Hz y multiplos (112, 115-124, 205, 220, 223, 230-234).
  * Registros con marcapasos (se excluyen): 102, 104, 107, 217.
  * Division inter-paciente DS1/DS2 de de Chazal et al. (IEEE TBME 2004), 22 + 22 registros.
  * Clases AAMI: N (N,L,R,e,j), S (A,a,J,S), V (V,E), F (F), Q (/,f,Q).  Q se descarta (15 latidos).
"""
import os
import numpy as np
from scipy import signal

FS = 360
PRE, POST = 90, 110                      # ventana de 200 muestras (0.556 s) alrededor del pico R
DS1 = [101, 106, 108, 109, 112, 114, 115, 116, 118, 119, 122, 124,
       201, 203, 205, 207, 208, 209, 215, 220, 223, 230]
DS2 = [100, 103, 105, 111, 113, 117, 121, 123, 200, 202, 210, 212, 213, 214,
       219, 221, 222, 228, 231, 232, 233, 234]
DOUBLE_SPEED = {112, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124,
                205, 220, 223, 230, 231, 232, 233, 234}
CLASSES = ["N", "S", "V", "F"]
AAMI = {"N": 0, "L": 0, "R": 0, "e": 0, "j": 0,
        "A": 1, "a": 1, "J": 1, "S": 1,
        "V": 2, "E": 2,
        "F": 3}


# ------------------------------------------------------------------ preprocesado
def preprocess(x, fs=FS, mains=60.0, hp=0.5, causal=False):
    """Alta (0.5 Hz, quita linea base) + notch (interferencia de red).
    causal=False -> fase cero (sosfiltfilt), valido para analisis offline.
    causal=True  -> sosfilt, lo que haria un dispositivo en tiempo real (introduce retardo de fase)."""
    f = signal.sosfilt if causal else signal.sosfiltfilt
    sos_hp = signal.butter(2, hp, btype="highpass", fs=fs, output="sos")
    y = f(sos_hp, x)
    if mains is not None and mains < fs / 2:
        b, a = signal.iirnotch(mains, Q=30.0, fs=fs)
        y = f(signal.tf2sos(b, a), y)
    return y


# ---------------------------------------------------------------- deteccion QRS
def detect_qrs(x, fs=FS, refine=0.05):
    """Detector tipo Pan-Tompkins simplificado (version didactica):
    pasa-banda 5-15 Hz -> derivada -> cuadrado -> integracion en ventana de 150 ms -> umbral adaptativo.
    Devuelve indices de muestra de los picos R sobre la senal x."""
    sos = signal.butter(2, [5, 15], btype="bandpass", fs=fs, output="sos")
    xb = signal.sosfiltfilt(sos, x)
    d = np.gradient(xb)
    sq = d ** 2
    w = int(0.150 * fs)
    mwi = np.convolve(sq, np.ones(w) / w, mode="same")
    cand, props = signal.find_peaks(mwi, distance=int(0.2 * fs))
    h = mwi[cand]
    keep = []
    half = int(5 * fs)
    for i, p in enumerate(cand):
        near = h[(cand > p - half) & (cand < p + half)]
        thr = 0.3 * np.percentile(near, 90)
        if h[i] >= thr:
            keep.append(p)
    keep = np.array(keep, dtype=int)
    # refinar al maximo de |x| en +-50 ms (el integrador desplaza el pico)
    r = int(refine * fs)
    out = []
    for p in keep:
        a, b = max(0, p - w), min(len(x), p + r)
        seg = np.abs(xb[a:b])
        out.append(a + int(np.argmax(seg)))
    out = np.unique(np.array(out, dtype=int))
    # quitar duplicados a <200 ms conservando el mayor
    final = []
    for p in out:
        if final and p - final[-1] < int(0.2 * fs):
            if abs(xb[p]) > abs(xb[final[-1]]):
                final[-1] = p
        else:
            final.append(p)
    return np.array(final, dtype=int)


def match_detections(det, ref, tol=int(0.15 * FS)):
    """Empareja detecciones con anotaciones de referencia (tolerancia por defecto 150 ms, parametro nuestro).
    Devuelve (TP, FP, FN, sensibilidad, PPV)."""
    det, ref = np.sort(det), np.sort(ref)
    used = np.zeros(len(det), bool)
    tp = 0
    for r in ref:
        j = np.searchsorted(det, r)
        best = None
        for c in (j - 1, j):
            if 0 <= c < len(det) and not used[c] and abs(det[c] - r) <= tol:
                if best is None or abs(det[c] - r) < abs(det[best] - r):
                    best = c
        if best is not None:
            used[best] = True; tp += 1
    fp, fn = len(det) - tp, len(ref) - tp
    return tp, fp, fn, tp / max(len(ref), 1), tp / max(len(det), 1)


# ------------------------------------------------------------------- segmentacion
def extract_beats(x, r_idx, pre=PRE, post=POST):
    r_idx = np.asarray(r_idx)
    ok = (r_idx - pre >= 0) & (r_idx + post <= len(x))
    r_ok = r_idx[ok]
    X = np.stack([x[r - pre:r + post] for r in r_ok]) if len(r_ok) else np.zeros((0, pre + post))
    return X, ok


def rr_features(r, fs=FS):
    """Rasgos de intervalo RR por latido (r = posiciones de los picos R, ordenadas).
    Devuelve (n, 5): [RR previo, RR siguiente, previo/medio_local, siguiente/medio_local, medio_local] (segundos).
    medio_local = media de los ultimos 10 RR previos. En los extremos se repite el unico RR disponible.
    Un latido prematuro (tipico de la clase S) tiene RR previo corto y RR siguiente largo."""
    r = np.asarray(r, dtype=float)
    n = len(r)
    if n < 2:
        return np.ones((n, 5), np.float32)
    rr = np.clip(np.diff(r) / fs, 0.15, 3.0)
    pre = np.concatenate([[rr[0]], rr])
    post = np.concatenate([rr, [rr[-1]]])
    loc = np.array([pre[max(0, i - 9):i + 1].mean() for i in range(n)])
    return np.stack([pre, post, pre / loc, post / loc, loc], axis=1).astype(np.float32)


def load_record(path, record, use_detector=False, causal=False, return_rr=False):
    """Lee un registro MIT-BIH (carpeta local con .dat/.hea/.atr), lo filtra y devuelve latidos etiquetados.
    Si use_detector=True, los picos R vienen del detector propio y la etiqueta se toma de la anotacion mas cercana."""
    import wfdb
    rec = wfdb.rdrecord(os.path.join(path, str(record)))
    ann = wfdb.rdann(os.path.join(path, str(record)), "atr")
    ch = rec.sig_name.index("MLII") if "MLII" in rec.sig_name else 0
    x = rec.p_signal[:, ch]                                       # mV
    mains = 30.0 if int(record) in DOUBLE_SPEED else 60.0
    xf = preprocess(x, rec.fs, mains=mains, causal=causal)
    samples = np.asarray(ann.sample)
    syms = np.array(ann.symbol)
    is_beat = np.array([s in AAMI for s in syms])
    r_ref, lab_ref = samples[is_beat], np.array([AAMI[s] for s in syms[is_beat]])
    if not use_detector:
        r_use, lab = r_ref, lab_ref
    else:
        det = detect_qrs(xf, rec.fs)
        j = np.searchsorted(r_ref, det)
        lab, r_use = [], []
        for d, jj in zip(det, j):
            c = [k for k in (jj - 1, jj) if 0 <= k < len(r_ref)]
            if not c:
                continue
            k = min(c, key=lambda q: abs(r_ref[q] - d))
            if abs(r_ref[k] - d) <= int(0.15 * rec.fs):
                lab.append(lab_ref[k]); r_use.append(d)
        r_use, lab = np.array(r_use, int), np.array(lab, int)
    X, ok = extract_beats(xf, r_use)
    y = lab[ok].astype(np.int64)
    print(f"  registro {record}: canal={rec.sig_name[ch]:>5s}  latidos={len(y):5d}  por clase N,S,V,F = {np.bincount(y, minlength=4).tolist()}")
    if return_rr:
        return X.astype(np.float32), y, xf, r_ref, rr_features(r_use, rec.fs)[ok]
    return X.astype(np.float32), y, xf, r_ref


def build_dataset(path, records, cache=None, with_rr=False, **kw):
    """Devuelve (X, y, g) o, con with_rr=True, (X, y, g, F) con los rasgos RR de cada latido."""
    if cache and os.path.exists(cache):
        d = np.load(cache)
        if not with_rr:
            return d["X"], d["y"], d["g"]
        if "F" in d.files:
            return d["X"], d["y"], d["g"], d["F"]
    Xs, ys, gs, Fs = [], [], [], []
    for r in records:
        out = load_record(path, r, return_rr=with_rr, **kw)
        Xs.append(out[0]); ys.append(out[1]); gs.append(np.full(len(out[1]), r))
        if with_rr: Fs.append(out[4])
    X, y, g = np.concatenate(Xs), np.concatenate(ys), np.concatenate(gs)
    F = np.concatenate(Fs) if with_rr else None
    if cache:
        if with_rr: np.savez_compressed(cache, X=X, y=y, g=g, F=F)
        else: np.savez_compressed(cache, X=X, y=y, g=g)
    return (X, y, g, F) if with_rr else (X, y, g)
