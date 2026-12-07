"""Descarga MIT-BIH Arrhythmia Database (PhysioNet) en ./mitdb usando el paquete wfdb."""
import wfdb
wfdb.dl_database("mitdb", dl_dir="mitdb")
print("Listo: carpeta ./mitdb con 48 registros (.dat .hea .atr)")
