"""Regenera docs/Guia_Proyecto_ECG_OFDM.pdf y .docx desde guide_src/content.py (una sola fuente para ambos formatos).
Requisitos: pip install -r requirements-docs.txt ; Node.js y `npm install docx` (en esta carpeta o global).
Uso (desde la raiz del repo):  python build_guide.py"""
import json, os, shutil, subprocess, sys
from PIL import Image

root = os.path.dirname(os.path.abspath(__file__)); os.chdir(root)
env = dict(os.environ, PYTHONPATH=root)
run = lambda cmd: subprocess.run(cmd, check=True, env=env)

run([sys.executable, "guide_src/content.py"])                      # -> guia_content.json (texto + tablas + referencias a figuras)
B = json.load(open("guia_content.json", encoding="utf-8"))
for b in B:                                                          # proporcion de cada imagen para maquetarla
    if b["t"] == "img":
        w, h = Image.open(b["p"]).size; b["ar"] = h / w
json.dump(B, open("guia_content2.json", "w", encoding="utf-8"), ensure_ascii=False)
run([sys.executable, "guide_src/render_pdf.py"])                    # -> Guia_Proyecto_ECG_OFDM.pdf (ReportLab, solo ASCII en formulas)
run(["node", "guide_src/render_docx.js"])                           # -> Guia_Proyecto_ECG_OFDM.docx (docx-js)
os.makedirs("docs", exist_ok=True)
for f in ("Guia_Proyecto_ECG_OFDM.pdf", "Guia_Proyecto_ECG_OFDM.docx"):
    shutil.move(f, os.path.join("docs", f))
for f in ("guia_content.json", "guia_content2.json"):
    os.remove(f)
print("Guia regenerada en docs/")
