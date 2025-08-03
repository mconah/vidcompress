@echo off
REM Video Compression App Launcher for Windows
REM This script starts the Flask web application

echo 🎬 Starting Video Compression App...
echo ==================================

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

REM Display Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do echo 🐍 Python version: %%i

REM Create directories if they don't exist
if not exist "uploads" mkdir uploads
if not exist "outputs" mkdir outputs
echo 📁 Created necessary directories

REM Check if required packages are available
echo 🔍 Checking required packages...

python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo ❌ Flask is not installed
    echo Please install Flask and try again
    pause
    exit /b 1
)

python -c "import cv2" >nul 2>&1
if errorlevel 1 (
    echo ❌ OpenCV is not installed
    echo Please install opencv-python and try again
    pause
    exit /b 1
)

python -c "import numpy" >nul 2>&1
if errorlevel 1 (
    echo ❌ NumPy is not installed
    echo Please install numpy and try again
    pause
    exit /b 1
)

python -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo ❌ Pillow is not installed
    echo Please install Pillow and try again
    pause
    exit /b 1
)

echo ✅ All required packages are available
echo.
echo 🚀 Starting the web server...
echo 📡 The app will be available at: http://localhost:5000
echo 🛑 Press Ctrl+C to stop the server
echo.

REM Start the Flask app
python app.py

pause
