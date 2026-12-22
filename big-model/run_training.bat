@echo off
cd /d "%~dp0"
python -c "import torch, numpy; print(\"PyTorch\", torch.__version__, \"| GPU found:\", torch.cuda.is_available())"
if errorlevel 1 (
  echo.
  echo Python, PyTorch or numpy is missing. See README.txt.
  pause
  exit /b
)
python train_600k.py %*
pause
