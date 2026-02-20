@echo off
echo Starting Veda AI Backend...
start /B python main.py
echo Waiting for backend to initialize...
timeout /t 5
echo Opening Veda AI Frontend...
start index.html
echo System Active.
pause
os