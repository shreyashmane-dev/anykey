@echo off
where python >nul 2>nul
if %errorlevel%==0 (
  python "%USERPROFILE%\.claude\ccuse.py" %*
  exit /b %errorlevel%
)
if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" (
  "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%USERPROFILE%\.claude\ccuse.py" %*
  exit /b %errorlevel%
)
echo Error: Python 3 was not found on PATH.
exit /b 1
