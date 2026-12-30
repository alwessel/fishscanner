@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Virtual environment not found. Please run setup.cmd first
    pause
    exit /b 1
)
echo Running FishScanner... press ESC to stop.
python main_ocean.py
set "EXIT_CODE=%errorlevel%"
if not "%EXIT_CODE%"=="0" (
    echo FishScanner stopped with an error, exit code %EXIT_CODE%
    pause
)
exit /b %EXIT_CODE%
