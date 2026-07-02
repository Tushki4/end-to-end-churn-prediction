@echo off
REM ---------------------------------------------------------------
REM  One-click launcher for the LIVE Streamlit app.
REM  Requires Python to be installed on this machine.
REM  (For a zero-install demo, just open standalone_demo.html instead.)
REM ---------------------------------------------------------------
cd /d "%~dp0"
echo Installing dependencies (first run only)...
py -m pip install -r requirements.txt
echo.
echo Starting the app — your browser will open shortly.
echo Close this window (or press Ctrl+C) to stop it.
py -m streamlit run app.py
pause
