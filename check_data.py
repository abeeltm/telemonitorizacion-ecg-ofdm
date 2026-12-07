"""Comprueba la lectura del MIT-BIH: imprime recuento por clase de DS1 y DS2."""
import numpy as np
import ecgproc as E
for name, recs in (("DS1", E.DS1), ("DS2", E.DS2)):
    X, y, g = E.build_dataset("mitdb", recs)
    print(name, "N,S,V,F =", np.bincount(y, minlength=4))
