@echo off
rem ejecutar_todo.bat - Prepara el entorno y lanza la ejecucion final (Windows). Basta con hacer doble clic.
rem Pasos: busca Python 3.10-3.13 -> crea .venv -> instala requirements -> descarga MIT-BIH (si falta)
rem        -> comprueba los datos -> run_final.ps1 (3 semillas + agregacion en results\final).
setlocal
cd /d "%~dp0"
set LOG=%CD%\preparacion_log.txt
echo ==== Inicio %date% %time% ==== > "%LOG%"

set PY=
for %%V in (3.13 3.12 3.11 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys; assert (3,10) <= sys.version_info[:2] <= (3,13)" >nul 2>&1 && set "PY=python"
)
rem Rutas tipicas de instalacion (por si el PATH aun no se ha actualizado tras instalar)
for %%V in (313 312 311 310) do (
  if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe""
  if not defined PY if exist "%ProgramFiles%\Python%%V\python.exe" set "PY="%ProgramFiles%\Python%%V\python.exe""
)
if not defined PY (
  echo [ERROR] No encuentro Python 3.10 - 3.13. PyTorch no funciona con Python 3.14 en Windows.
  echo         Instala Python 3.13 (por ejemplo: winget install Python.Python.3.13^) y vuelve a ejecutar este archivo.
  pause & exit /b 1
)
echo [1/5] Python encontrado: %PY%

if not exist ".venv\Scripts\python.exe" (
  echo [2/5] Creando el entorno virtual .venv ...
  %PY% -m venv .venv >> "%LOG%" 2>&1 || (echo [ERROR] No se pudo crear .venv. Mira preparacion_log.txt & pause & exit /b 1)
) else (
  echo [2/5] El entorno .venv ya existe.
)
set "PATH=%CD%\.venv\Scripts;%PATH%"

echo [3/5] Instalando librerias (numpy, scipy, scikit-learn, matplotlib, torch, wfdb). Puede tardar varios minutos...
python -m pip install --upgrade pip >> "%LOG%" 2>&1
python -m pip install -r requirements.txt >> "%LOG%" 2>&1 || (echo [ERROR] Fallo la instalacion. Mira preparacion_log.txt & pause & exit /b 1)

if not exist "mitdb\100.hea" (
  echo [4/5] Descargando MIT-BIH de PhysioNet (unos 83 MB^)...
  python download_data.py >> "%LOG%" 2>&1 || (echo [ERROR] Fallo la descarga. Mira preparacion_log.txt & pause & exit /b 1)
) else (
  echo [4/5] Los datos MIT-BIH ya estan en mitdb.
)
echo       Comprobando los datos...
python check_data.py > check_data_log.txt 2>&1 || (echo [ERROR] Fallo check_data. Mira check_data_log.txt & pause & exit /b 1)
findstr /b "DS1 DS2" check_data_log.txt

echo [5/5] Ejecucion final: 3 semillas (unos 20 min cada una en un PC normal). No cierres esta ventana.
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\run_final.ps1" mitdb
if errorlevel 1 (echo [ERROR] La ejecucion final fallo. Mira results\final\s*\log.txt & pause & exit /b 1)

echo.
echo ==== TERMINADO %date% %time% ====  Resultados en results\final  (resumen.md)
echo ==== Fin %date% %time% ==== >> "%LOG%"
pause
