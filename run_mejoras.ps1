# run_mejoras.ps1 - Evalua las mejoras (mitigacion en el receptor y UEP) con las CNN de la ejecucion final.
# Requiere haber ejecutado antes run_final.ps1 (results\final\s0..s2 con resultados.json y cnn.pt).
# Uso:  .\run_mejoras.ps1 [carpeta_mitdb]
$ErrorActionPreference = "Continue"
$data = if ($args.Count -ge 1) { $args[0] } else { "mitdb" }
$env:PYTHONIOENCODING = "utf-8"
foreach ($s in 0, 1, 2) {
    $dir = "results/final/s$s"
    if (-not (Test-Path "$dir/cnn.pt")) { Write-Host "Falta $dir/cnn.pt: ejecuta antes run_final.ps1"; exit 1 }
    Write-Host "=== Mejoras, semilla $s ===  (inicio: $(Get-Date -Format 'HH:mm:ss'))"
    python -u run_mejoras.py --dir $dir --data_dir $data 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath "$dir/mejoras_log.txt"
    if ($LASTEXITCODE -ne 0) { Write-Host "Fallo en la semilla $s. Revisa $dir/mejoras_log.txt"; exit 1 }
}
Write-Host "Listo (fin: $(Get-Date -Format 'HH:mm:ss')). Resultados en results/final/s*/mejoras.json"
