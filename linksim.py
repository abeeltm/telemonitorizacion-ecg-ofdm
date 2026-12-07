"""
linksim.py - Enlace OFDM con canal AWGN / Rayleigh y codificacion convolucional.

Cadena completa (bits -> bits):
  bits -> [codif. convolucional K=7 (171,133)] -> [entrelazado] -> mapeo BPSK/QPSK
       -> IFFT + prefijo ciclico -> canal (AWGN o Rayleigh multitrayecto) + ruido
       -> quitar CP + FFT -> ecualizador / LLR -> [desentrelazado] -> [Viterbi soft] -> bits

Supuestos (declararlos en la memoria):
  * CSI perfecta en el receptor (el receptor conoce H_k exacto).
  * Un canal Rayleigh independiente por cada simbolo OFDM (desvanecimiento rapido).
  * La energia del prefijo ciclico NO se cobra en Eb/N0 (convencion habitual).
  * Es2 = 1; la relacion Es/N0 = Eb/N0 * k * Rc  (k = bits por simbolo, Rc = tasa del codigo).
"""
import numpy as np
from math import erfc, sqrt

# ----------------------------------------------------------------- cuantizacion
def float_to_bits(x_mv, nbits=11, vmax=5.0):
    """x [n_beats, n_samples] en mV -> bits [n_beats, n_samples*nbits] (MSB primero).
    Rango [-vmax, +vmax) mV en 2**nbits niveles (MIT-BIH: 11 bits sobre 10 mV)."""
    levels = 2 ** nbits
    idx = np.floor((np.asarray(x_mv) + vmax) / (2 * vmax) * levels).astype(np.int64)
    idx = np.clip(idx, 0, levels - 1)
    shifts = np.arange(nbits - 1, -1, -1)
    bits = ((idx[..., None] >> shifts) & 1).astype(np.uint8)
    return bits.reshape(idx.shape[0], -1)

def bits_to_float(bits, nbits=11, vmax=5.0):
    b = bits.reshape(bits.shape[0], -1, nbits).astype(np.int64)
    shifts = np.arange(nbits - 1, -1, -1)
    idx = (b << shifts).sum(-1)
    return (idx + 0.5) / (2 ** nbits) * 2 * vmax - vmax

# ------------------------------------------------------- codigo convolucional
G = (0o171, 0o133)          # generadores K=7, tasa 1/2 (el mismo que IEEE 802.11)
K = 7

def conv_encode(u):
    """u [B,n] uint8 -> [B, 2*(n+6)] uint8 (con 6 bits de cola a cero)."""
    B, n = u.shape
    ut = np.concatenate([u, np.zeros((B, K - 1), np.uint8)], axis=1)
    Tn = n + K - 1
    out = np.zeros((B, Tn, 2), np.uint8)
    for i, g in enumerate(G):
        acc = np.zeros((B, Tn), np.uint8)
        for j in range(K):
            if (g >> j) & 1:
                s = K - 1 - j                       # retardo de este tap
                sh = np.zeros_like(ut)
                if s == 0:
                    sh = ut
                else:
                    sh[:, s:] = ut[:, :-s]
                acc ^= sh
        out[:, :, i] = acc
    return out.reshape(B, -1)

def _trellis():
    pred = np.zeros((64, 2), np.int64)
    sym = np.zeros((64, 2, 2))
    for ns in range(64):
        u = ns >> 5
        for b in range(2):
            p = ((ns & 31) << 1) | b
            reg = (u << 6) | p
            pred[ns, b] = p
            for i, g in enumerate(G):
                sym[ns, b, i] = 1 - 2 * (bin(reg & g).count("1") & 1)
    return pred, sym.reshape(128, 2)
_PRED, _SYM = _trellis()

def viterbi_decode(L, chunk=256):
    """Viterbi de decision SUAVE. L [B, 2*T]: >0 favorece el bit 0. Devuelve [B, T-6] uint8."""
    B0 = L.shape[0]
    T = L.shape[1] // 2
    res = []
    for c0 in range(0, B0, chunk):
        Lc = L[c0:c0 + chunk].reshape(-1, T, 2).astype(np.float64)
        B = Lc.shape[0]
        pm = np.full((B, 64), -1e30); pm[:, 0] = 0.0
        dec = np.empty((T, B, 64), np.uint8)
        for t in range(T):
            bm = (Lc[:, t, :] @ _SYM.T).reshape(B, 64, 2)
            cand = pm[:, _PRED] + bm
            b = cand[..., 1] > cand[..., 0]
            dec[t] = b
            pm = np.where(b, cand[..., 1], cand[..., 0])
            pm -= pm.max(axis=1, keepdims=True)
        state = np.zeros(B, np.int64)              # la cola fuerza estado final 0
        bits = np.empty((B, T), np.uint8)
        ar = np.arange(B)
        for t in range(T - 1, -1, -1):
            b = dec[t, ar, state]
            bits[:, t] = state >> 5
            state = ((state & 31) << 1) | b
        res.append(bits[:, :T - (K - 1)])
    return np.concatenate(res, axis=0)

# ------------------------------------------------------------------ enlace OFDM
class OFDMLink:
    def __init__(self, nfft=64, ncp=16, mod="bpsk", coded=False, channel="awgn",
                 ntaps=4, decay=1.5, seed=0):
        assert mod in ("bpsk", "qpsk") and channel in ("awgn", "rayleigh")
        self.nfft, self.ncp, self.mod, self.coded, self.channel = nfft, ncp, mod, coded, channel
        self.k = 1 if mod == "bpsk" else 2
        self.rc = 0.5 if coded else 1.0
        self.ntaps = ntaps if channel == "rayleigh" else 1
        p = np.exp(-np.arange(self.ntaps) / decay); self.pdp = p / p.sum()
        assert self.ntaps - 1 <= ncp, "el CP debe cubrir la dispersion del canal"
        self.seed = seed
        self._perm = {}

    def _interleaver(self, n):
        if n not in self._perm:
            self._perm[n] = np.random.RandomState(1234).permutation(n)
        return self._perm[n]

    def ebn0_to_n0(self, ebn0_db):
        esn0 = 10 ** (ebn0_db / 10) * self.k * self.rc
        return 1.0 / esn0                     # Es = 1

    def transmit(self, bits, ebn0_db, rng):
        """bits [B,n] uint8 -> bits recibidos [B,n] uint8."""
        B, n = bits.shape
        N, ncp, k = self.nfft, self.ncp, self.k
        n0 = self.ebn0_to_n0(ebn0_db)
        tx = conv_encode(bits) if self.coded else bits
        nc = tx.shape[1]
        if self.coded:
            perm = self._interleaver(nc); tx = tx[:, perm]
        per_sym = N * k
        S = int(np.ceil(nc / per_sym))
        pad = S * per_sym - nc
        txp = np.concatenate([tx, np.zeros((B, pad), np.uint8)], axis=1)
        b = txp.reshape(B, S, N, k)
        if self.mod == "bpsk":
            X = (1 - 2.0 * b[..., 0]).astype(np.complex128)
        else:
            X = ((1 - 2.0 * b[..., 0]) + 1j * (1 - 2.0 * b[..., 1])) / np.sqrt(2)
        # OFDM: IFFT unitaria + prefijo ciclico
        x = np.fft.ifft(X, axis=-1) * np.sqrt(N)
        xcp = np.concatenate([x[..., -ncp:], x], axis=-1)
        M = N + ncp
        # canal
        if self.channel == "rayleigh":
            h = (rng.standard_normal((B, S, self.ntaps)) + 1j * rng.standard_normal((B, S, self.ntaps)))
            h = h * np.sqrt(self.pdp / 2)
        else:
            h = np.ones((B, S, 1), np.complex128)
        y = np.zeros_like(xcp)
        for l in range(self.ntaps):
            y[..., l:] += h[..., l:l + 1] * xcp[..., :M - l]
        noise = (rng.standard_normal(y.shape) + 1j * rng.standard_normal(y.shape)) * np.sqrt(n0 / 2)
        y = y + noise
        Y = np.fft.fft(y[..., ncp:], axis=-1) / np.sqrt(N)
        H = np.fft.fft(h, n=N, axis=-1)
        z = Y * np.conj(H)                      # combinacion de maxima razon (pondera por |H|^2)
        if self.mod == "bpsk":
            L = z.real[..., None]
        else:
            L = np.stack([z.real, z.imag], axis=-1)
        L = L.reshape(B, S * per_sym)[:, :nc]
        if self.coded:
            Ld = np.zeros_like(L); Ld[:, perm] = L
            return viterbi_decode(Ld)
        return (L < 0).astype(np.uint8)

# ------------------------------------------------------------------ teoria
def q_func(x):
    return 0.5 * erfc(x / sqrt(2))

def ber_bpsk_awgn(ebn0_db):
    g = 10 ** (np.asarray(ebn0_db, float) / 10)
    return np.array([q_func(sqrt(2 * v)) for v in np.atleast_1d(g)])

def ber_bpsk_rayleigh(ebn0_db):
    g = 10 ** (np.asarray(ebn0_db, float) / 10)
    return 0.5 * (1 - np.sqrt(g / (1 + g)))
