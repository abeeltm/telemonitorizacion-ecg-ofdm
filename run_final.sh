#!/usr/bin/env bash
# run_final.sh - Ejecucion final (Linux / macOS / Colab)
# 3 semillas, rejilla fina hasta 40 dB, con RR y comparacion con SVM. Despues agrega las semillas.
# Uso:  bash run_final.sh [carpeta_mitdb]      (por defecto ./mitdb)
# Salida: results/final/s0, s1, s2 (resultados.json, figuras, log.txt) y results/final/resumen.md + figuras medias.
set -euo pipefail
DATA="${1:-mitdb}"
EBN0="0 2 3 4 5 6 7 8 9 10 12 14 16 20 24 28 32 36 40"

if [ ! -f "$DATA/100.hea" ]; then
  echo "No encuentro los registros MIT-BIH en '$DATA' (falta 100.hea). Ejecuta antes: python download_data.py"
  exit 1
fi

for s in 0 1 2; do
  out="results/final/s$s"
  mkdir -p "$out"
  echo "=== Semilla $s -> $out ===  (inicio: $(date +%H:%M:%S))"
  # shellcheck disable=SC2086
  python -u run_experiment.py --data_dir "$DATA" --rr --n_cap 3000 --epochs 15 --also_svm \
      --seed "$s" --out "$out" --ebn0 $EBN0 2>&1 | tee "$out/log.txt"
done

python aggregate_results.py results/final/s0 results/final/s1 results/final/s2 --out results/final
echo "Listo (fin: $(date +%H:%M:%S)). Revisa results/final/resumen.md"
