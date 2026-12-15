@echo off
rem ejecutar_mejoras.bat - Doble clic DESPUES de ejecutar_todo.bat. Evalua la mitigacion en el receptor y la UEP.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Ejecuta antes ejecutar_todo.bat & pause & exit /b 1)
set "PATH=%CD%\.venv\Scripts;%PATH%"
echo Evaluando las mejoras con las 3 semillas (unos 5-10 min por semilla). No cierres esta ventana.
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\run_mejoras.ps1" mitdb
if errorlevel 1 (echo [ERROR] Mira results\final\s*\mejoras_log.txt & pause & exit /b 1)
echo.
echo ==== TERMINADO ====  Resultados en results\final\s*\mejoras.json
pause
