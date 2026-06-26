@echo off
title Storage Report Bot
color 0F

echo ==========================================
echo    STORAGE REPORT BOT
echo ==========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found in PATH!
    echo.
    echo Please install Python from https://python.org
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

REM Check for required packages
echo Checking required packages...
python -c "import psutil, humanize, rich" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing required packages...
    python -m pip install psutil humanize rich
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install packages!
        pause
        exit /b 1
    )
    echo [OK] Packages installed!
)

REM Get the directory where this batch file is located
set "SCRIPT_DIR=%~dp0"
set "BOT_PATH=%SCRIPT_DIR%storage_bot.py"

if not exist "%BOT_PATH%" (
    echo [ERROR] storage_bot.py not found in: %SCRIPT_DIR%
    echo Make sure storage_bot.py is in the same folder as this batch file.
    pause
    exit /b 1
)

:MENU
cls
echo ==========================================
echo    STORAGE REPORT BOT - MAIN MENU
echo ==========================================
echo.
echo [1] Interactive Menu (Recommended)
echo [2] Quick Scan (My User Folder)
echo [3] Full PC Scan (All Drives)
echo [4] Scan Specific Folder
echo [5] Preview Cleanup (Dry Run - Safe)
echo [6] Run Live Cleanup (Deletes Files!)
echo [7] Export Report to JSON
echo [8] Exit
echo.
set /p choice="Enter your choice (1-8): "

if "%choice%"=="1" goto INTERACTIVE
if "%choice%"=="2" goto QUICK
if "%choice%"=="3" goto FULL
if "%choice%"=="4" goto SPECIFIC
if "%choice%"=="5" goto CLEANUP_DRY
if "%choice%"=="6" goto CLEANUP_LIVE
if "%choice%"=="7" goto EXPORT
if "%choice%"=="8" goto EXIT
goto MENU

:INTERACTIVE
python "%BOT_PATH%"
pause
goto MENU

:QUICK
python "%BOT_PATH%"
pause
goto MENU

:FULL
echo.
echo [WARNING] This will scan ALL drives including system files.
echo It may take several minutes...
echo.
pause
python "%BOT_PATH%" --full
pause
goto MENU

:SPECIFIC
echo.
set /p folder="Enter folder path (e.g., C:\Users\Kene\Downloads): "
set /p minsize="Minimum file size in MB (default 50): "
if "%minsize%"=="" set minsize=50
python "%BOT_PATH%" --scan "%folder%" --min-size %minsize%
pause
goto MENU

:CLEANUP_DRY
echo.
echo [INFO] Running DRY RUN - No files will be deleted!
echo This will show you what CAN be cleaned.
echo.
pause
python "%BOT_PATH%" --cleanup
pause
goto MENU

:CLEANUP_LIVE
echo.
echo [WARNING] This will PERMANENTLY DELETE files!
echo Includes: temp files, browser caches, old logs, recycle bin
echo.
set /p confirm="Type YES to proceed: "
if /I not "%confirm%"=="YES" goto MENU
echo.
echo Starting cleanup...
python "%BOT_PATH%" --cleanup-live
pause
goto MENU

:EXPORT
python "%BOT_PATH%" --export
pause
goto MENU

:EXIT
echo.
echo Goodbye!
timeout /t 2 >nul
exit /b 0