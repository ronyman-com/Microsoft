@echo off
title RecoverKeySoftware Installer Builder
echo RecoverKeySoftware Installer Build Script
echo ========================================

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.6 or later
    pause
    exit /b 1
)

:: Check if required packages are installed
echo Checking required packages...
pip install cx_Freeze >nul 2>&1
if errorlevel 1 (
    echo ERROR: Failed to install cx_Freeze
    echo Please install manually: pip install cx_Freeze
    pause
    exit /b 1
)

pip install psutil >nul 2>&1

:: Create icons directory if it doesn't exist
if not exist "icons" mkdir icons

:: Check if icons exist
if not exist "icons\app_icon.ico" (
    echo WARNING: App icon not found at 'icons\app_icon.ico'
    echo Creating default icon placeholder...
    :: You can add icon creation logic here or provide your own icons
)

if not exist "icons\setup_icon.ico" (
    echo WARNING: Setup icon not found at 'icons\setup_icon.ico'
)

:: Run the build process
echo Starting build process...
python build_installer.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED!
    pause
    exit /b 1
) else (
    echo.
    echo BUILD SUCCESSFUL!
    echo.
    echo Generated files:
    echo - RecoverKeySoftware_Setup.exe (in Output folder)
    echo - RecoverKeySoftware_Portable_vX.X.X.zip
    echo.
)

pause