@echo off
cd /d "%~dp0viewer"
where pythonw >nul 2>nul
if errorlevel 1 (
  echo This view needs Python 3, from python.org or the Microsoft Store.
  echo The search itself does not need it.
  pause
  exit /b
)
start "" pythonw viewer.py
