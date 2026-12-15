@echo off
rem ejecutar_mejoras.bat - Doble clic DESPUES de ejecutar_todo.bat.
rem 1) Evalua la mitigacion en el receptor y la UEP con las CNN de la ejecucion final.
rem 2) Ejecuta la memoria (Memoria.ipynb) con los datos reales y guarda las salidas.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Ejecuta antes ejecutar_todo.bat & pause & exit /b 1)
set "PATH=%CD%\.venv\Scripts;%PATH%"
echo [1/2] Evaluando las mejoras con las 3 semillas. No cierres esta ventana.
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\run_mejoras.ps1" mitdb
if errorlevel 1 (echo [ERROR] Mira results\final\s*\mejoras_log.txt & pause & exit /b 1)
echo [2/2] Ejecutando la memoria con los resultados finales...
python -m pip install -r requirements-memoria.txt > memoria_log.txt 2>&1
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 Memoria.ipynb >> memoria_log.txt 2>&1
if errorlevel 1 (echo [ERROR] Fallo al ejecutar la memoria. Mira memoria_log.txt & pause & exit /b 1)
echo.
echo ==== TERMINADO ====  Mejoras en results\final\s*\mejoras.json y memoria actualizada (Memoria.ipynb)
pause
