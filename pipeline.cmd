@echo off
rem Starts pipeline.py with the Python that comes with FightingEngine.
setlocal
if "%FE_DIR%"=="" set "FE_DIR=%LOCALAPPDATA%\Programs\FightingEngine\0.1.0"
set "PY=%FE_DIR%\Runtime\python\python.exe"
if not exist "%PY%" (
  echo FightingEngine was not found at %FE_DIR%
  echo Install it, or set the variable FE_DIR to its folder.
  exit /b 1
)
"%PY%" "%~dp0pipeline.py" %*
exit /b %ERRORLEVEL%
