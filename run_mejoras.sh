#!/usr/bin/env bash
# run_mejoras.sh - Evalua las mejoras con las CNN de la ejecucion final (Linux/macOS/Colab).  Uso: bash run_mejoras.sh [mitdb]
set -euo pipefail
DATA="${1:-mitdb}"
for s in 0 1 2; do
  dir="results/final/s$s"
  [ -f "$dir/cnn.pt" ] || { echo "Falta $dir/cnn.pt: ejecuta antes run_final.sh"; exit 1; }
  echo "=== Mejoras, semilla $s ==="
  python -u run_mejoras.py --dir "$dir" --data_dir "$DATA" 2>&1 | tee "$dir/mejoras_log.txt"
done
