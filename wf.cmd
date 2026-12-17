@echo off
setlocal
pushd "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv-wallpaper\Scripts\python.exe" (
  echo Missing .venv-wallpaper\Scripts\python.exe. Install requirements-wallpaper.txt first.
  popd
  exit /b 2
)
".venv-wallpaper\Scripts\python.exe" -m workflow %*
set "WF_EXIT=%ERRORLEVEL%"
popd
exit /b %WF_EXIT%
