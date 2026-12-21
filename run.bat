@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
) else (
    set "PYTHON=python"
)
%PYTHON% --version
if errorlevel 1 (
    echo Install Python 3.9 or newer ^(3.12+ recommended^) and try again.
    pause
    exit /b 1
)
%PYTHON% -m pip install --prefer-binary -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)
%PYTHON% -m streamlit run app.py --server.headless false
pause
