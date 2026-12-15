# run_final.ps1 - Ejecucion final (Windows / PowerShell)
# 3 semillas, rejilla fina hasta 40 dB, con RR y comparacion con SVM. Despues agrega las semillas.
# Uso (con el entorno virtual activado y MIT-BIH en .\mitdb):
#     .\run_final.ps1                # datos en .\mitdb
#     .\run_final.ps1 C:\ruta\mitdb  # datos en otra carpeta
# Salida: results\final\s0, s1, s2 (resultados.json, figuras, log.txt) y results\final\resumen.md + figuras medias.

$ErrorActionPreference = "Continue"
$data = if ($args.Count -ge 1) { $args[0] } else { "mitdb" }
$ebn0 = @(0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 20, 24, 28, 32, 36, 40)
$env:PYTHONIOENCODING = "utf-8"

if (-not (Test-Path (Join-Path $data "100.hea"))) {
    Write-Host "No encuentro los registros MIT-BIH en '$data' (falta 100.hea). Ejecuta antes: python download_data.py"
    exit 1
}

foreach ($s in 0, 1, 2) {
    $out = "results/final/s$s"
    New-Item -ItemType Directory -Force $out | Out-Null
    Write-Host "=== Semilla $s -> $out ===  (inicio: $(Get-Date -Format 'HH:mm:ss'))"
    python -u run_experiment.py --data_dir $data --rr --n_cap 3000 --epochs 15 --also_svm `
        --seed $s --out $out --ebn0 $ebn0 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath "$out/log.txt"
    if ($LASTEXITCODE -ne 0) { Write-Host "Fallo en la semilla $s. Revisa $out/log.txt"; exit 1 }
}

python aggregate_results.py results/final/s0 results/final/s1 results/final/s2 --out results/final
Write-Host "Listo (fin: $(Get-Date -Format 'HH:mm:ss')). Revisa results/final/resumen.md"
