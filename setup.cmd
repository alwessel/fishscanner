@echo off
cd /d "%~dp0"

echo.
echo === FishScanner Windows Setup ===
echo.

:: Use the first command that starts Python 3.12
echo Looking for Python 3.12...
set "PYTHON_CMD="
call :try_python python3.12
if not defined PYTHON_CMD call :try_python py -3.12
if not defined PYTHON_CMD call :try_python python
if not defined PYTHON_CMD (
    echo ERROR: Python 3.12 not found. Install it from https://www.python.org/downloads/
    pause
    exit /b 1
)
echo Using: %PYTHON_CMD%
%PYTHON_CMD% --version

:: Remove existing venv if present
if exist venv (
    echo Removing existing virtual environment...
    rmdir /s /q venv
)

:: Create virtual environment
echo Creating virtual environment...
%PYTHON_CMD% -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
:: sleep 1 to wait for venv script creation
timeout /t 1 >nul

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

:: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

:: Install requirements
echo Installing requirements from requirements.txt...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install requirements from requirements.txt
    pause
    exit /b 1
)

:: Verify installation
echo Verifying installation...
python -c "import numpy, cv2, watchdog, pillow_heif; print('NumPy', numpy.__version__, '/ OpenCV', cv2.__version__)"
if errorlevel 1 goto verify_failed
python -c "import sys, OpenGL, OpenGL.GLUT as glut; print('PyOpenGL', OpenGL.__version__, '/ GLUT found:', bool(glut.glutInit)); sys.exit(not glut.glutInit)"
if errorlevel 1 goto verify_failed

:: Success message
echo.
echo === Setup Complete! ===
echo.
echo FishScanner has been successfully set up!
echo.
echo To run the application start: run.bat
echo.
pause
exit /b 0

:verify_failed
echo ERROR: The installed packages do not work, see the message above
pause
exit /b 1

:: Sets PYTHON_CMD to the given command if it starts Python 3.12
:try_python
%* -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=%*"
exit /b 0
