@echo off
cd /d "%~dp0"
call conda activate toefl_training
if errorlevel 1 (echo Run conda env create -f environment.yml first & pause & exit /b 1)
start "" http://127.0.0.1:8000
python main.py
pause
