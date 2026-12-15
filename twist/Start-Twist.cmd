@echo off
setlocal
cd /d "%~dp0"
if not exist "vodka-launcher.exe" (
  echo Copy the Twist files next to vodka-launcher.exe first.
  pause
  exit /b 1
)
if not exist "vodka.exe" exit /b 1
if not exist "shader-replace\2dc364df5d3278b8.compute.dxil" exit /b 1
rem Settings apply to this launcher session and its game process only.
set "LARP_CORES=free"
set "LARP_THIN_THREADS=10"
set "LARP_THIN_PRIORITY=normal"
set "LARP_SUBMIT_AHEAD=0"
set "LARP_CUT_PSO_PRELOAD=1"
start "" "%~dp0vodka-launcher.exe"
