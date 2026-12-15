"""
mejoras.py - Dos mejoras evaluadas sobre el sistema base (no cambian linksim.py, que esta validado):

1) MITIGACION EN EL RECEPTOR (hipotesis H4): `mitigar(X)`
   Un bit alto erroneo produce un pico aislado de una sola muestra (b10 = 5 mV, b9 = 2.5 mV, b8 = 1.25 mV,
   b7 = 0.625 mV). Antes del z-score, cada muestra se compara con la mediana de ella y sus dos vecinas;
   si se aleja mas de `umbral_mv` se sustituye por esa mediana (filtro de Hampel simplificado).
   Con un ECG limpio a 360 Hz la diferencia entre una muestra y la mediana de 3 es pequena
   (se comprueba en la memoria aplicando la mitigacion a los latidos sin canal).

2) PROTECCION DESIGUAL DE ERRORES (UEP): `UEPLink`
   De los 11 bits de cada muestra, solo los `n_prot` mas significativos pasan por el codigo
   convolucional K=7 R=1/2 (el mismo de linksim.py); el resto va sin codificar. Todo el paquete se
   entrelaza y viaja por el mismo enlace OFDM. Con n_prot = 4:
       bits de canal = 2*(4*200 + 6) + 7*200 = 3012   (sin codigo 2200, codigo completo 4412)
   Eb/N0 se sigue definiendo por bit de INFORMACION: Es/N0 = Eb/N0 * k * (2200 / bits_de_canal).
"""
import numpy as np
from scipy.signal import medfilt
from linksim import OFDMLink, conv_encode, viterbi_decode

NB, NS = 11, 200          # bits por muestra, muestras por latido


# ------------------------------------------------------------------ 1) mitigacion
def mitigar(X, umbral_mv=0.5, k=3):
    """X [latidos, muestras] en mV -> copia con los picos aislados sustituidos por la mediana local."""
    X = np.asarray(X, np.float32)
    M = medfilt(X, kernel_size=(1, k)).astype(np.float32)
    out = X.copy()
    mask = np.abs(X - M) > umbral_mv
    out[mask] = M[mask]
    return out


def frac_corregidas(X, umbral_mv=0.5, k=3):
    """Fraccion de muestras que la mitigacion modifica (para comprobar que no toca el ECG limpio)."""
    X = np.asarray(X, np.float32)
    return float((np.abs(X - medfilt(X, kernel_size=(1, k))) > umbral_mv).mean())


# ------------------------------------------------------------------ 2) UEP
class UEPLink(OFDMLink):
    """Enlace OFDM con proteccion desigual: codigo convolucional solo en los n_prot bits altos de cada muestra."""

    def __init__(self, n_prot=4, **kw):
        kw = dict(kw); kw["coded"] = False                       # la codificacion la gestiona esta clase
        super().__init__(**kw)
        assert 0 < n_prot < NB
        self.n_prot = n_prot
        self.n_ch = 2 * (n_prot * NS + 6) + (NB - n_prot) * NS     # bits de canal por latido
        self.rc = NB * NS / self.n_ch                              # tasa efectiva (para Eb/N0)

    def _split(self, bits):
        b = bits.reshape(bits.shape[0], NS, NB)                    # MSB primero
        return b[:, :, :self.n_prot].reshape(len(b), -1), b[:, :, self.n_prot:].reshape(len(b), -1)

    def _join(self, hi, lo):
        B = hi.shape[0]
        return np.concatenate([hi.reshape(B, NS, self.n_prot), lo.reshape(B, NS, NB - self.n_prot)], axis=2).reshape(B, -1)

    def _canal(self, tx, ebn0_db, rng):
        """Bits de canal [B, n] -> valores suaves [B, n] tras OFDM + canal + ecualizacion (igual que OFDMLink)."""
        B, nc = tx.shape
        N, ncp, k = self.nfft, self.ncp, self.k
        n0 = self.ebn0_to_n0(ebn0_db)
        per_sym = N * k
        S = int(np.ceil(nc / per_sym))
        txp = np.concatenate([tx, np.zeros((B, S * per_sym - nc), np.uint8)], axis=1)
        b = txp.reshape(B, S, N, k)
        if self.mod == "bpsk":
            X = (1 - 2.0 * b[..., 0]).astype(np.complex128)
        else:
            X = ((1 - 2.0 * b[..., 0]) + 1j * (1 - 2.0 * b[..., 1])) / np.sqrt(2)
        x = np.fft.ifft(X, axis=-1) * np.sqrt(N)
        xcp = np.concatenate([x[..., -ncp:], x], axis=-1)
        M = N + ncp
        if self.channel == "rayleigh":
            h = (rng.standard_normal((B, S, self.ntaps)) + 1j * rng.standard_normal((B, S, self.ntaps))) * np.sqrt(self.pdp / 2)
        else:
            h = np.ones((B, S, 1), np.complex128)
        y = np.zeros_like(xcp)
        for l in range(self.ntaps):
            y[..., l:] += h[..., l:l + 1] * xcp[..., :M - l]
        y = y + (rng.standard_normal(y.shape) + 1j * rng.standard_normal(y.shape)) * np.sqrt(n0 / 2)
        Y = np.fft.fft(y[..., ncp:], axis=-1) / np.sqrt(N)
        H = np.fft.fft(h, n=N, axis=-1)
        z = Y * np.conj(H)
        L = z.real[..., None] if self.mod == "bpsk" else np.stack([z.real, z.imag], axis=-1)
        return L.reshape(B, S * per_sym)[:, :nc]

    def transmit(self, bits, ebn0_db, rng):
        hi, lo = self._split(bits)
        tx = np.concatenate([conv_encode(hi), lo], axis=1)
        assert tx.shape[1] == self.n_ch
        perm = self._interleaver(self.n_ch)
        L = self._canal(tx[:, perm], ebn0_db, rng)
        Ld = np.zeros_like(L); Ld[:, perm] = L
        nhc = 2 * (self.n_prot * NS + 6)
        hi_rx = viterbi_decode(Ld[:, :nhc])
        lo_rx = (Ld[:, nhc:] < 0).astype(np.uint8)
        return self._join(hi_rx, lo_rx)


def ber_por_bit(tx_bits, rx_bits):
    """BER de cada posicion de bit (b10..b0) a lo largo de todas las muestras."""
    e = (tx_bits != rx_bits).reshape(tx_bits.shape[0], NS, NB)
    return e.mean(axis=(0, 1))
